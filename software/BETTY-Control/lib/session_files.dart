// SPDX-License-Identifier: MIT
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:file_selector/file_selector.dart';
import 'package:flutter/services.dart';

const maxSessionBytes = 512 * 1024;
const sessionFile = XTypeGroup(
  label: 'BETTY session',
  extensions: ['json'],
  uniformTypeIdentifiers: ['public.json'],
  mimeTypes: ['application/json'],
);

// The shared JS schema performs mixer validation. Limit the platform bridge
// to a user-picked file and a versioned JSON envelope, never arbitrary paths.
void checkEnvelope(String text) {
  if (text.length > maxSessionBytes ||
      utf8.encode(text).length > maxSessionBytes) {
    throw const FormatException('Session too large');
  }
  final doc = jsonDecode(text);
  if (doc is! Map ||
      doc['format'] != 'betty.session' ||
      doc['version'] != 1 ||
      doc['scene'] is! Map ||
      doc['scene']['scene'] is! String) {
    throw const FormatException('Expected a BETTY session');
  }
}

String suggestedName(String name) {
  final title = name
      .replaceFirst(RegExp(r'\.betty\.json$'), '')
      .replaceAll(RegExp('[^a-zA-Z0-9 _-]'), '_')
      .trim();
  return '${title.isEmpty || title.length > 48 ? "Session" : title}.betty.json';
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
        final text = utf8.decode(bytes.takeBytes());
        checkEnvelope(text);
        return text;
      }
      if (args.length != 3 || args.first != 'save') {
        throw const FormatException();
      }
      final name = suggestedName(args[1] as String);
      final text = args[2] as String;
      checkEnvelope(text);
      if (Platform.isAndroid) {
        return await _android.invokeMethod<bool>('save', {
          'name': name,
          'text': text,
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
      if (!target.path.toLowerCase().endsWith('.json')) {
        throw const FormatException();
      }
      await File(target.path).writeAsString(text, flush: true);
      return true;
    } finally {
      _busy = false;
    }
  }
}
