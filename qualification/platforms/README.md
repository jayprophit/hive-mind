# Hive Mind platform checks

The Hive platform tests workflow installs tools on disposable public GitHub runners.
It runs for pull requests changing these checks. After it reaches the default
branch, use Actions → Hive platform tests → Run workflow for any branch.
Use the job log and revision for evidence. A queued, skipped or failed job
does not qualify the platform.

| Target | Exercise | Scope |
| --- | --- | --- |
| Intel Mac, Windows x64, Linux ARM64 | Assert kernel and architecture, run both Python suites | Hosted native runners |
| Android 35 | Boot x86_64 AVD, compile a Java probe to DEX, query health and proposals from ART | Emulated Android client against a loopback host, no Android app or physical phone |
| Chrome | Load the dashboard and proposals at three window sizes, exercise the device page | Linux Chrome, no Chromebook claim |
| Arduino Uno | Compile with Arduino CLI and verify the firmware self-test marker in simavr | ATmega328P simulation only, no flashing |
| Apple Silicon | Use verify-repo with its macOS input enabled | Separate opt-in workflow |

## Real devices

Use a checkout of the target revision and run from the repository root.
Record the revision, board or OS version, test output and any missing tools.
Do not record credentials or private device identifiers.

- On a Raspberry Pi with Python 3.11+ and the project's cryptography dependency,
  run `python3 qualification/platforms/pi.py`. It checks the device tree before
  starting both suites. An ARM64 server alone is not a Raspberry Pi result.
- On a Chromebook with Linux development support, run
  `python3 qualification/platforms/chromebook.py` in Linux. Open
  `http://localhost:8787/device-check` in the ChromeOS browser. The page
  checks the embedded dashboard and its API-backed proposal list. Browser
  identification is advisory. Confirm the OS independently on the device.
  Stop the loopback server with Ctrl+C. Do not expose the port publicly.
- The Uno companion uses the built-in LED. Its bench protocol expects
  newline-terminated HM1:OK at 9600 baud and turns the indicator off after
  five seconds without updates. The simulator checks the parser, not wiring,
  upload, serial delivery or real timing. No hardware is written by CI.

## Tooling

Use an isolated Linux runner with KVM and the Android SDK for android.sh.
The SDK must already have the applicable licences accepted. Use a disposable
AVD and reserve emulator port 5580. The script does not select attached phones.
For uno.sh install Arduino CLI and simavr. Neither harness provisions a cloud
lease. Browser tests use Chrome, ChromeDriver and Selenium 4.
