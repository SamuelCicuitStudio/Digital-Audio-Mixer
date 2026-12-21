// SPDX-License-Identifier: MIT
import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'package:path_provider/path_provider.dart';
import 'console.dart';

Future<void> main(List<String> arguments) async {
  final smoke = Platform.isWindows && arguments.contains('--smoke');
  if (smoke) Timer(const Duration(seconds: 45), () => exit(18));
  WidgetsFlutterBinding.ensureInitialized();
  Widget home;
  try {
    WebViewEnvironment? env;
    if (Platform.isWindows) {
      final folder = await getApplicationSupportDirectory();
      env = await WebViewEnvironment.create(
        settings: WebViewEnvironmentSettings(
          userDataFolder: '${folder.path}/${smoke ? "smoke" : "webview"}',
        ),
      );
    }
    home = Console(environment: env, smoke: smoke);
  } catch (error) {
    if (smoke) exit(11);
    home = const Center(
      child: Text('BETTY Control could not start. Check the system web view.'),
    );
  }
  runApp(
    MaterialApp(
      title: 'BETTY Control',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(),
      home: Scaffold(
        backgroundColor: const Color(0xff101519),
        body: SafeArea(child: home),
      ),
    ),
  );
}
