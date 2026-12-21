// SPDX-License-Identifier: MIT
import 'package:betty_control/console.dart';
import 'package:betty_control/session_files.dart';
import 'package:flutter_test/flutter_test.dart';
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
        contains('betty.session'),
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
  test('session document and file boundaries', () async {
    checkEnvelope(
      '{"format":"betty.session","version":1,"scene":{"scene":"Soundcheck"}}',
    );
    for (final text in [
      '[]',
      '{}',
      '{"format":"betty.session","version":4,"scene":{}}',
      'a' * (maxSessionBytes + 1),
    ]) {
      expect(() => checkEnvelope(text), throwsFormatException);
    }
    expect(suggestedName('Show.betty.json'), 'Show.betty.json');
    expect(suggestedName('../../entry').contains('/'), isFalse);
    final files = SessionFiles();
    await expectLater(files.handle(['delete']), throwsFormatException);
    await expectLater(files.handle(['save', 'a', '{}']), throwsFormatException);
  });
}
