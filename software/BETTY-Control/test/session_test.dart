// SPDX-License-Identifier: MIT
import 'package:betty_control/console.dart';
import 'package:betty_control/session_files.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'package:flutter/services.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test(
    'embedded assets include the offline console and session code',
    () async {
      expect(
        await rootBundle.loadString(entry),
        contains('js/session-files.js'),
      );
      expect(
        await rootBundle.loadString('bundle/console/js/session-files.js'),
        contains('BettyCompact.encode'),
      );
    },
  );
  test('only a local asset entry can start the bridge', () {
    for (final prefix in [
      'file:///android_asset/flutter_assets',
      'file:///C:/BETTY/data/flutter_assets',
    ]) {
      expect(isConsole(Uri.parse('$prefix/$entry')), isTrue);
    }
    for (final url in [
      'https://example.org/flutter_assets/$entry',
      'file://server/flutter_assets/$entry',
      'file:///other.html',
      'file:///flutter_assets/$entry?external=1',
    ]) {
      expect(isConsole(Uri.parse(url)), isFalse);
    }
  });
  test('bridge checks the complete installed path including spaces', () {
    final location = Uri.file(
      'C:/My BETTY/data/flutter_assets/$entry',
      windows: true,
    );
    expect(isConsole(location, expected: location), isTrue);
    expect(isConsole(WebUri(location.toString()), expected: location), isTrue);
    final android = Uri.parse('file:///android_asset/flutter_assets/$entry');
    expect(isConsole(WebUri(android.toString()), expected: android), isTrue);
    for (final path in [
      'file:///C:/other/flutter_assets/$entry',
      '$location#other',
      '$location?other=1',
    ]) {
      expect(isConsole(Uri.parse(path), expected: location), isFalse);
    }
  });
  test('session document and file boundaries', () async {
    checkEnvelope(Uint8List.fromList([1, 120, 156, 1, 0, 0, 0, 0, 1]));
    for (final data in [
      Uint8List(0),
      Uint8List.fromList([123, 125]),
      Uint8List.fromList([2, 120, 156, 1, 0, 0, 0, 0, 1]),
      Uint8List(maxSessionBytes + 1),
    ]) {
      expect(() => checkEnvelope(data), throwsFormatException);
    }
    expect(suggestedName('Show.betty'), 'Show.betty');
    expect(suggestedName('../../entry').contains('/'), isFalse);
    final files = SessionFiles();
    await expectLater(files.handle(['delete']), throwsFormatException);
    await expectLater(files.handle(['save', 'a', '{}']), throwsFormatException);
  });
}
