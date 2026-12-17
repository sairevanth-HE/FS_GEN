# Stack: Flutter (Dart 3.14, web + mobile, no backend)

- Slug: `flutter`
- Format: v2, single half. Read `_shared/v2-project.md` first (question model, README, statement,
  config); there is no `frontend/`/`backend/` split and no React half.
- Reference: setter question 41683 "[Flutter] Split the Bill" (Hard).
- Runtime: Flutter 3.50 / Dart 3.14 (`flutter@3.50`). Material widgets come from the
  `material_ui` package (`import 'package:material_ui/material_ui.dart';`), not
  `package:flutter/material.dart`. Verified
  2026-12-16 on Flutter 3.50.3: a generated Medium question installed, booted and passed every gate. Ship
  `unvalidated` only when the toolchain is missing. Generation NEEDS the SDK anyway: `web/`,
  `.metadata` and `pubspec.lock` come from `flutter create`, never written by hand.
- Statement: "Framework: Flutter 3.50, Dart 3.14, Material 3", "Testing Framework: flutter_test",
  "Port: `5000` (web)". README stack line: "Flutter 3.50 · Dart 3.14 · Material 3 · `flutter_test`".

## File structure

```
<project>/
  README.md                  # v2 README, one row: app/ | Flutter ... | 5000 (web); plus a File | What table
  app/
    pubspec.yaml             # verbatim except name
    pubspec.lock             # from flutter pub get (shipped, as in the reference)
    analysis_options.yaml    # verbatim
    .metadata                # from flutter create
    web/                     # from flutter create --platforms=web (index.html, manifest.json, icons)
    lib/
      main.dart              # MaterialApp shell; complete
      src/
        <logic>.dart         # pure Dart functions/classes: the logic tickets (split.dart, money.dart)
        <screen>.dart        # the StatefulWidget screen ticket (split_screen.dart)
    tool/to_junit.dart       # verbatim (flutter test --machine -> JUnit, dependency-free)
    test/<feature>_test.dart               # hidden: logic tests + testWidgets
    sample_test/<feature>_sample_test.dart # sample
```

Create the project with `flutter create --platforms=web --project-name <snake_name> app`, delete
`test/widget_test.dart` and the generated `README.md`, then write the files below. Keep the generated `.gitignore`; remove `.idea/` and `*.iml`. Money is `int`
paise everywhere (`₹1 = 100 paise`); formatting/parsing helpers live in a logic file.

## Verbatim files

`pubspec.yaml` (change only `name`; add no dependency):

```yaml
name: split_bill
description: "A new Flutter project."
publish_to: 'none'
version: 0.1.0+1

environment:
  sdk: ^3.14.0

dependencies:
  flutter:
    sdk: flutter
  material_ui: ^1.1.0

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^6.0.0

flutter:
  uses-material-design: true
```

```yaml
include: package:flutter_lints/flutter.yaml

analyzer:
  exclude:
    - build/**
    - web/**
```

`analysis_options.yaml` is the block above. `tool/to_junit.dart`:

```dart
// Converts `flutter test --machine` (JSON lines on stdin) into a JUnit XML report.
//   flutter test --machine test | dart run tool/to_junit.dart > xunittest-report.xml
//   flutter test --machine sample_test | dart run tool/to_junit.dart > xunittest-report.xml
// Part of the scoring setup: kept dependency-free (dart:io and dart:convert only).
import 'dart:convert';
import 'dart:io';

String esc(String s) => s
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');

Future<void> main() async {
  final names = <int, String>{};
  final starts = <int, int>{};
  final errors = <int, StringBuffer>{};
  final cases = <String>[];
  var failures = 0;
  await for (final line in stdin.transform(utf8.decoder).transform(const LineSplitter())) {
    if (!line.startsWith('{')) continue;
    final Map<String, dynamic> event;
    try {
      event = jsonDecode(line) as Map<String, dynamic>;
    } on FormatException {
      continue;
    }
    switch (event['type']) {
      case 'testStart':
        final test = event['test'] as Map<String, dynamic>;
        names[test['id'] as int] = test['name'] as String;
        starts[test['id'] as int] = event['time'] as int;
      case 'error':
        (errors[event['testID'] as int] ??= StringBuffer())
          ..writeln(event['error'])
          ..writeln(event['stackTrace']);
      case 'testDone':
        if (event['hidden'] == true) continue; // the "loading <file>" pseudo-tests
        final id = event['testID'] as int;
        final seconds = ((event['time'] as int) - (starts[id] ?? 0)) / 1000;
        final name = esc(names[id] ?? 'test $id');
        final failed = event['result'] != 'success' || errors.containsKey(id);
        if (failed) {
          failures++;
          final message = esc((errors[id]?.toString() ?? event['result'].toString()).trim());
          cases.add('    <testcase classname="flutter" name="$name" time="$seconds">\n'
              '      <failure message="test failed">$message</failure>\n    </testcase>');
        } else if (event['skipped'] == true) {
          cases.add('    <testcase classname="flutter" name="$name" time="$seconds"><skipped/></testcase>');
        } else {
          cases.add('    <testcase classname="flutter" name="$name" time="$seconds"/>');
        }
    }
  }
  stdout.writeln('<?xml version="1.0" encoding="UTF-8"?>');
  stdout.writeln('<testsuites tests="${cases.length}" failures="$failures">');
  stdout.writeln('  <testsuite name="flutter" tests="${cases.length}" failures="$failures" errors="0">');
  cases.forEach(stdout.writeln);
  stdout.writeln('  </testsuite>');
  stdout.writeln('</testsuites>');
}
```

`lib/main.dart` (change only the class name, the title, the screen import and `home:`):

```dart
import 'package:material_ui/material_ui.dart';

import 'src/split_screen.dart';

void main() {
  runApp(const SplitBillApp());
}

class SplitBillApp extends StatelessWidget {
  const SplitBillApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Split the Bill',
      theme: ThemeData(colorSchemeSeed: Colors.teal),
      home: const SplitScreen(),
    );
  }
}
```

## Stub convention

Logic tickets: top-level functions with final signatures, `// TODO(<ID>): <one line>. Rules in the
question description.` above, body a neutral value (`return [];`, `return 0;`) that is no hidden
test's expected answer. Value classes the tests compare (`Share`, `BillItem`) are complete with
`==`/`hashCode`. The screen ticket: the widget exists with its `static const` **keys** declared
(the tests find widgets by these keys and the statement lists them), and `build` renders only the
first field. Reference screen stub:

```dart
import 'package:material_ui/material_ui.dart';

// The screen can use formatRupees / parseRupees (money.dart) and splitBill / splitByShares
// (split.dart).

/// The bill-splitting screen.
///
/// TODO(SPL-805): finish the screen. The acceptance criteria are in the question description.
/// The tests find widgets by these keys: put each one on the matching widget.
class SplitScreen extends StatefulWidget {
  const SplitScreen({super.key});

  static const totalField = Key('total');
  static const personField = Key('person');
  static const addPersonButton = Key('add-person');
  static const tipChoice = Key('tip');
  static const weightedToggle = Key('weighted');

  /// The shares box for one person, when splitting by weight.
  static Key weightField(String name) => Key('weight-$name');

  @override
  State<SplitScreen> createState() => _SplitScreenState();
}

class _SplitScreenState extends State<SplitScreen> {
  final _total = TextEditingController();

  @override
  void dispose() {
    _total.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Split the Bill')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            key: SplitScreen.totalField,
            controller: _total,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Bill total (₹)'),
          ),
        ],
      ),
    );
  }
}
```

## Tests (flutter_test)

Logic: `test('SPL-801: ...', () { expect(splitBill(...), [...]); })` on pure functions.
Screen: `testWidgets('SPL-805: ...', (tester) async { await tester.pumpWidget(const <App>()); ...
await tester.enterText(find.byKey(<Screen>.totalField), '1000'); await tester.pump(); expect(find.text('Total ₹1,050.00'), findsOneWidget); })`.
Hard reference: 24 logic tests + 10 widget tests hidden, 3 sample. Reference sample file:

```dart
import 'package:flutter_test/flutter_test.dart';
import 'package:split_bill/src/split.dart';

void main() {
  test('splits an even bill equally', () {
    expect(splitBill(120000, ['Asha', 'Ravi', 'Zoya']), [
      const Share('Asha', 40000),
      const Share('Ravi', 40000),
      const Share('Zoya', 40000),
    ]);
  });

  test('splits by weight', () {
    expect(splitByShares(60000, ['Asha', 'Ravi'], [2, 1]), [
      const Share('Asha', 40000),
      const Share('Ravi', 20000),
    ]);
  });

  test('charges an item to the people who shared it', () {
    expect(
      splitItems(const [BillItem('Lassi', 12000, ['Ravi'])], ['Asha', 'Ravi']),
      [const Share('Asha', 0), const Share('Ravi', 12000)],
    );
  });
}
```

## Platform config

One side only: `config_type: FRONTEND`, `framework: Flutter`, `environment: flutter@3.50`,
`base: dart`, `source: app`, port 5000, `pages: {}`. From the reference's saved config (the
setter's Flutter defaults leave the test commands empty):

| | Commands |
|---|---|
| build | `flutter pub get`, `flutter pub global activate junitreport` |
| deploy | `flutter run -d web-server --web-hostname 0.0.0.0 --web-port 5000` |
| tests | `flutter test --machine test/<feature>_test.dart > test_output.txt`, `dart pub global run junitreport:tojunit --input test_output.txt --output xunittest-report.xml` |
| sample_tests | `flutter test --machine sample_test/<feature>_sample_test.dart > test_output.txt`, `dart pub global run junitreport:tojunit --input test_output.txt --output xunittest-report.xml` |
| xmlpath | `xunittest-report.xml` |

`flutter test` exits 1 when any test fails. Whether the platform still runs the second (report)
command is unverified: check a partly correct submission on the setter. `junitreport` writes failed
widget tests as `<error>`, so count `<failure>` and `<error>`.

Keep one hidden and one sample file so the commands name them exactly. README "Tests" block:
`cd app && flutter test sample_test`. Statement: no "Setup" make bullets (only the Run/Submit
bullets, see `_shared/v2-project.md` section 5).
