// SPDX-License-Identifier: MIT
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:file_selector/file_selector.dart';
import 'package:flutter/services.dart';

const maxSessionBytes = 512 * 1024;
const sessionFile = XTypeGroup(
  label: 'BETTY session',
  extensions: ['betty'],
  uniformTypeIdentifiers: ['public.data'],
  mimeTypes: ['application/octet-stream'],
);

// The shared JS schema performs mixer validation. Limit the platform bridge
// to a user-picked binary record. JS performs bounded decompression and
// validates the full session before presenting it to the operator.
void checkEnvelope(Uint8List bytes) {
  if (bytes.length < 9 ||
      bytes.length > maxSessionBytes ||
      bytes[0] != 1 ||
      bytes[1] != 0x78 ||
      ((bytes[1] << 8) + bytes[2]) % 31 != 0) {
    throw const FormatException('Expected a compact BETTY session');
  }
}

String suggestedName(String name) {
  final title = name
      .replaceFirst(RegExp(r'\.betty$'), '')
      .replaceAll(RegExp('[^a-zA-Z0-9 _-]'), '_')
      .trim();
  return '${title.isEmpty || title.length > 48 ? "Session" : title}.betty';
}

class SessionFiles {
  static const _android = MethodChannel('studio.samuelcircuit.betty/session');
  bool _busy = false;

  Future<Object?> handle(List<dynamic> args) async {
    if (_busy) throw StateError('File picker already open');
    _busy = true;
    try {
      if (args.length == 1 && args.first == 'open') {
        final file = await openFile(acceptedTypeGroups: [sessionFile]);
        if (file == null) return null;
        if (await file.length() > maxSessionBytes) {
          throw const FormatException();
        }
        final bytes = BytesBuilder(copy: false);
        await for (final chunk in file.openRead()) {
          if (bytes.length + chunk.length > maxSessionBytes) {
            throw const FormatException();
          }
          bytes.add(chunk);
        }
        final record = bytes.takeBytes();
        checkEnvelope(record);
        return base64Encode(record);
      }
      if (args.length != 3 || args.first != 'save') {
        throw const FormatException();
      }
      final name = suggestedName(args[1] as String);
      final encoded = args[2] as String;
      if (encoded.length > ((maxSessionBytes + 2) ~/ 3) * 4) {
        throw const FormatException();
      }
      final record = base64Decode(encoded);
      checkEnvelope(record);
      if (Platform.isAndroid) {
        return await _android.invokeMethod<bool>('save', {
          'name': name,
          'bytes': record,
        });
      }
      if (!(Platform.isWindows || Platform.isMacOS)) {
        throw UnsupportedError('System export adapter unavailable');
      }
      final target = await getSaveLocation(
        suggestedName: name,
        acceptedTypeGroups: [sessionFile],
      );
      if (target == null) return false;
      if (!target.path.toLowerCase().endsWith('.betty')) {
        throw const FormatException();
      }
      await File(target.path).writeAsBytes(record, flush: true);
      return true;
    } finally {
      _busy = false;
    }
  }
}
