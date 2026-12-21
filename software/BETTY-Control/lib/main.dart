// SPDX-License-Identifier: MIT
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_inappwebview/flutter_inappwebview.dart';
import 'package:path_provider/path_provider.dart';
import 'console.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  Widget home;
  try {
    WebViewEnvironment? env;
    if (Platform.isWindows) {
      final folder = await getApplicationSupportDirectory();
      env = await WebViewEnvironment.create(
        settings: WebViewEnvironmentSettings(
          userDataFolder: '${folder.path}/webview',
        ),
      );
    }
    home = Console(environment: env);
  } catch (error) {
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
