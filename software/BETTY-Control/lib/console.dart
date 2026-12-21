// SPDX-License-Identifier: MIT
import 'package:flutter/material.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'session_files.dart';

const entry = 'bundle/console/index.html';
bool isConsole(Uri? url) =>
    url != null &&
    url.scheme == 'file' &&
    url.host.isEmpty &&
    url.path.endsWith('/flutter_assets/$entry') &&
    !url.hasQuery;

const fileBridge = """
(() => {
  const call = (...args) => window.flutter_inappwebview.callHandler('sessionFile', ...args);
  window.BettyFiles = Object.freeze({
    open: () => call('open'),
    save: (name, text) => call('save', name, text)
  });
})();
""";

class Console extends StatefulWidget {
  const Console({super.key, this.environment});
  final WebViewEnvironment? environment;
  @override
  State<Console> createState() => _ConsoleState();
}

class _ConsoleState extends State<Console> {
  final files = SessionFiles();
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
          isConsole(action.request.url) &&
              (loaded == null || action.request.url == loaded)
          ? NavigationActionPolicy.ALLOW
          : NavigationActionPolicy.CANCEL,
      onWebViewCreated: (view) {
        view.addJavaScriptHandler(
          handlerName: 'sessionFile',
          callback: (args) async {
            final page = await view.getUrl();
            if (!isConsole(page) || loaded != page) {
              throw StateError('Unknown page');
            }
            return files.handle(args);
          },
        );
      },
      onLoadStop: (view, url) async {
        if (!isConsole(url) || (loaded != null && loaded != url)) {
          if (mounted) setState(() => failed = true);
          return;
        }
        loaded = url;
        await view.evaluateJavascript(source: fileBridge);
      },
      onReceivedError: (_, request, error) {
        if (request.isForMainFrame == true && mounted) {
          setState(() => failed = true);
        }
      },
    );
  }
}
