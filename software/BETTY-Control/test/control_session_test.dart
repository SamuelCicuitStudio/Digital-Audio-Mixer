// SPDX-License-Identifier: MIT
import 'package:betty_control/control_session.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const wireless = (serial: 'B123', path: ControlPath.wifiAP);
  const wired = (serial: 'B123', path: ControlPath.ethernet);

  test(
    'advertisements expire per path, withdrawals and duplicates are safe',
    () {
      var elapsed = Duration.zero;
      final directory = DeviceDirectory(elapsed: () => elapsed);
      directory.observe(wireless, const Duration(seconds: 2));
      directory.observe(wired, const Duration(seconds: 4));
      directory.observe(wired, const Duration(seconds: 5));
      expect(directory.devices, {
        'B123': {ControlPath.wifiAP, ControlPath.ethernet},
      });
      elapsed = const Duration(seconds: 2);
      expect(directory.devices, {
        'B123': {ControlPath.ethernet},
      });
      elapsed = const Duration(seconds: 4);
      expect(directory.devices, isNotEmpty);
      directory.observe(wired, Duration.zero);
      expect(directory.devices, isEmpty);
    },
  );

  test('all twelve route and role combinations need a fresh revision', () {
    final session = ControlSession();
    for (final path in ControlPath.values) {
      for (final role in Access.values) {
        final route = (serial: 'B123', path: path);
        final attempt = session.select(route);
        expect(session.snapshot(attempt, 1), isFalse);
        expect(session.authenticate(attempt, route, role), isTrue);
        expect(session.canEditMix(attempt, 1), isFalse);
        expect(session.snapshot(attempt, -1), isFalse);
        expect(session.snapshot(attempt, 0xffffffff), isFalse);
        expect(session.snapshot(attempt, 1), isTrue);
        expect(session.snapshot(attempt, 2), isTrue);
        expect(session.snapshot(attempt, 1), isFalse);
        expect(session.canEditMix(attempt, 1), isFalse);
        expect(session.canEditMix(attempt, 2), role != Access.musician);
        expect(
          session.canDisableWifi(attempt, 2),
          role == Access.administrator &&
              (path == ControlPath.ethernet || path == ControlPath.usbManagement),
        );
        session.disconnect();
        expect(session.canEditMix(attempt, 2), isFalse);
      }
    }
  });

  test('late authentication, wrong device and route changes fail closed', () {
    final session = ControlSession();
    final old = session.select(wired);
    final current = session.select(wireless);
    expect(session.authenticate(old, wired, Access.administrator), isFalse);
    expect(session.authenticate(current, wired, Access.administrator), isFalse);
    expect(session.snapshot(current, 3), isFalse);
    final retry = session.select(wired);
    expect(
      session.authenticate(retry, (
        serial: 'B321',
        path: wired.path,
      ), Access.administrator),
      isFalse,
    );
    expect(session.authenticate(retry, wired, Access.administrator), isFalse);
    final denied = session.select(wired);
    expect(session.authenticate(denied, wired, null), isFalse);
    expect(session.snapshot(denied, 3), isFalse);
  });
}
