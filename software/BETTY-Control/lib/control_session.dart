// SPDX-License-Identifier: MIT
/// Shared by the installed clients. Discovery does not confer access.
enum ControlPath { wifiAP, wifiSTA, ethernet, usbManagement }

enum Access { musician, engineer, administrator }

typedef Route = ({String serial, ControlPath path});

/// Expire each route separately. Use elapsed time so changes to the wall
/// clock during a show cannot extend an advertisement's lifetime.
class DeviceDirectory {
  DeviceDirectory({Duration Function()? elapsed})
    : _elapsed = elapsed ?? _timer();

  static Duration Function() _timer() {
    final watch = Stopwatch()..start();
    return () => watch.elapsed;
  }

  final Duration Function() _elapsed;
  final _expires = <Route, Duration>{};

  void observe(Route route, Duration ttl) {
    if (route.serial.trim().isEmpty) return;
    if (ttl <= Duration.zero) {
      _expires.remove(route);
    } else {
      _expires[route] = _elapsed() + ttl;
    }
  }

  Map<String, Set<ControlPath>> get devices {
    final now = _elapsed();
    _expires.removeWhere((_, deadline) => deadline <= now);
    final scan = <String, Set<ControlPath>>{};
    for (final route in _expires.keys) {
      (scan[route.serial] ??= {}).add(route.path);
    }
    return scan;
  }
}

/// One explicit connection attempt. Replies from an earlier device or path
/// cannot reopen a session, even when reconnecting to the same serial.
class ControlSession {
  int _attempt = 0;
  Route? _selection;
  Access? _access;
  int? _revision;

  void disconnect() {
    _attempt++;
    _selection = null;
    _access = null;
    _revision = null;
  }

  int select(Route selection) {
    disconnect();
    if (selection.serial.trim().isEmpty) {
      throw ArgumentError('Select a mixer with a serial number');
    }
    _selection = selection;
    return _attempt;
  }

  // Only the transport may report the verified device, ingress and role.
  // The web console and imported session files never supply this data.
  bool authenticate(int attempt, Route verified, Access? role) {
    if (attempt != _attempt || _selection == null) return false;
    if (_selection != verified || role == null) {
      disconnect();
      return false;
    }
    _access = role;
    _revision = null;
    return true;
  }

  bool snapshot(int attempt, int revision) {
    if (attempt != _attempt ||
        _access == null ||
        revision < (_revision ?? 0) ||
        revision >= 0xffffffff) {
      return false;
    }
    _revision = revision;
    return true;
  }

  bool canEditMix(int attempt, int revision) =>
      attempt == _attempt &&
      _revision == revision &&
      (_access == Access.engineer || _access == Access.administrator);

  bool canDisableWifi(int attempt, int revision) =>
      canEditMix(attempt, revision) &&
      _access == Access.administrator &&
      (_selection?.path == ControlPath.ethernet ||
          _selection?.path == ControlPath.usbManagement);
}
