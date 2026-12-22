// SPDX-License-Identifier: MIT
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'session_files.dart';

const entry = 'bundle/console/index.html';
Uri? consoleLocation() {
  if (Platform.isAndroid) {
    return Uri.parse('file:///android_asset/flutter_assets/$entry');
  }
  if (Platform.isWindows) {
    return File(
      Platform.resolvedExecutable,
    ).parent.uri.resolve('data/flutter_assets/$entry');
  }
  return null;
}

bool isConsole(Uri? url, {Uri? expected}) =>
    url != null &&
    url.scheme == 'file' &&
    url.host.isEmpty &&
    url.path.endsWith('/flutter_assets/$entry') &&
    !url.hasQuery &&
    !url.hasFragment &&
    (expected == null || Uri.tryParse(url.toString()) == expected);

const fileBridge = """
(() => {
  const call = (...args) => window.flutter_inappwebview.callHandler('sessionFile', ...args);
  window.BettyFiles = Object.freeze({
    open: async () => {
      const encoded = await call('open');
      return encoded === null ? null : BettyCompact.binary(encoded);
    },
    save: (name, bytes) => call('save', name, BettyCompact.base64(bytes))
  });
})();
""";

class Console extends StatefulWidget {
  const Console({super.key, this.environment, this.smoke = false});
  final bool smoke;
  final WebViewEnvironment? environment;
  @override
  State<Console> createState() => _ConsoleState();
}

class _ConsoleState extends State<Console> {
  final files = SessionFiles();
  final _entryUri = consoleLocation();
  bool _trusted(Uri? uri) => isConsole(uri, expected: _entryUri);
  Uri? loaded;
  bool failed = false;
  @override
  Widget build(BuildContext context) {
    if (failed) {
      return const Center(
        child: Text('Unable to open the local mixer. Check the app assets.'),
      );
    }
    return InAppWebView(
      webViewEnvironment: widget.environment,
      initialFile: entry,
      initialSettings: InAppWebViewSettings(
        useShouldOverrideUrlLoading: true,
        allowFileAccessFromFileURLs: false,
        allowUniversalAccessFromFileURLs: false,
        supportMultipleWindows: false,
        javaScriptCanOpenWindowsAutomatically: false,
        isInspectable: false,
        domStorageEnabled: true,
      ),
      shouldOverrideUrlLoading: (_, action) async =>
          _trusted(action.request.url) &&
              (loaded == null || action.request.url == loaded)
          ? NavigationActionPolicy.ALLOW
          : NavigationActionPolicy.CANCEL,
      onWebViewCreated: (view) {
        view.addJavaScriptHandler(
          handlerName: 'sessionFile',
          callback: (args) async {
            final page = await view.getUrl();
            if (!_trusted(page) || loaded != page) {
              throw StateError('Unknown page');
            }
            return files.handle(args);
          },
        );
      },
      onLoadStop: (view, url) async {
        if (!_trusted(url) || (loaded != null && loaded != url)) {
          if (widget.smoke) exit(12);
          if (mounted) setState(() => failed = true);
          return;
        }
        loaded = url;
        await view.evaluateJavascript(source: fileBridge);
        if (widget.smoke) {
          final ok = await view.evaluateJavascript(
            source: """
            (() => document.readyState === 'complete' &&
              !!document.querySelector('#navigation button') &&
              !!document.querySelector('#workspace .strips') &&
              document.querySelector('.brand img')?.naturalWidth > 0 &&
              document.styleSheets.length > 5 &&
              typeof CompressionStream === 'function' &&
              typeof DecompressionStream === 'function' &&
              BettyCompact.packRow(unit(0).channels[0].sends, 0).length === 18 &&
              BettyControlWire.protocol === 'betty.control.v1' &&
              BettyControlWire.encode(1, 0, 'mix.mute', {slot: 3, muted: true}).join(',') === '8,1,16,0,24,3' &&
              typeof window.BettyFiles?.open === 'function' &&
              typeof window.BettyFiles?.save === 'function' &&
              typeof window.flutter_inappwebview?.callHandler === 'function')()
          """,
          );
          exit(ok == true ? 0 : 13);
        }
      },
      onReceivedError: (_, request, error) {
        if (request.isForMainFrame == true && mounted) {
          if (widget.smoke) exit(14);
          setState(() => failed = true);
        }
      },
    );
  }
}
