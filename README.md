<p align="center"><img src="assets/logo_round_256.png" width="140" alt="VU3INI logo"></p>

<h1 align="center">VU3INI Scribd Downloader</h1>

<p align="center">A Windows 10/11 app that saves Scribd documents as PDF, Word (DOCX) or plain text (TXT).<br>
By Sasanka Boruah, VU3INI. Built on <a href="https://github.com/themrsami/scribd-downloader">scribd-downloader</a> by Usama Nazir.</p>

<p align="center"><a href="../../releases/latest"><b>Download the installer</b></a></p>

![Main window](docs/screenshots/main-window.png)

## Install

1. Go to [Releases](../../releases/latest) and download `VU3INI_Scribd_Downloader_Setup_v1.0.0.exe`.
2. Run it. The setup is not code-signed, so Windows SmartScreen may warn you. Click "More info", then "Run anyway".
3. Read and accept the Terms of Use, pick your shortcuts, and click Install.

The setup holds everything the app needs: Python 3.12, all libraries, Chrome for Testing 158 with its ChromeDriver, and the download engine. Nothing is downloaded during installation, and the app starts and runs without internet. Saving a document still needs internet, since the document lives on Scribd.

After installing, Tools > Run self-test checks that everything works. Every line should say PASS.

## What it does

- Paste one link or hundreds; each document gets its own row in the queue with page progress.
- Saves PDF (each page at its own size), DOCX (editable, with fonts, colours, lists and images) and TXT.
- Accepts locale sites (de., es., fr.), links without `www` or a title, and private shared links with `secret_password`. The password never appears in the log or history.
- Refuses links that are not Scribd documents, including lookalike domains.
- Renders on the CPU, on the GPU, or on both at once with parallel jobs. In Auto mode a document that fails on the GPU (out of memory, GPU process crash) is redone on the CPU.
- Has a settings window with five tabs, a searchable help, history, optional update checks for the engine, and light, dark and high-contrast themes.

| Start screen | Settings | Help |
| --- | --- | --- |
| ![Splash](docs/screenshots/splash.png) | ![Settings](docs/screenshots/settings.png) | ![Help](docs/screenshots/help.png) |

## Terms of use

The app is for personal, non-commercial use only. You alone are responsible for how you use it, and you must have the right to save each document you save. It must not be used to infringe copyright or to get around paywalls or other protection. The full terms are in [TERMS_OF_USE.md](TERMS_OF_USE.md) and are shown each time the app starts.

This project is not affiliated with or endorsed by Scribd, Inc.

## Running from source

The app is plain Python and Tkinter. With Python 3.12 and Google Chrome installed:

```
pip install -r requirements.txt
python main.pyw
```

Tests: `pip install pytest` and run `python -m pytest tests/test_app.py`. The end-to-end tests run the real engine and Chrome against a local imitation of Scribd's viewer (`tests/mock_scribd.py`), so they need no internet. Set `VU3INI_CHROME_ROOT` to a folder holding Chrome for Testing.

The `build` folder has the NSIS setup script and the C source of the small launcher exe. The latest test report is in [docs/vu3ini-test-report.md](docs/vu3ini-test-report.md).

## Credits

- [scribd-downloader](https://github.com/themrsami/scribd-downloader) by Usama Nazir (themrsami / fullstackusama), with contributions from rust-cpp and HBaz92. MIT licence. The `engine` and `extension` folders are copied from it unchanged.
- Python, Tcl/Tk, Selenium, Chrome for Testing and ChromeDriver, pypdf, python-docx, lxml, Pillow, trio, urllib3, certifi, websocket-client and their authors. The app's Help > Credits lists everyone by name, and the installed `licenses` folder has each licence.
- Windows packages of Python and Tcl/Tk from conda-forge. Setup wizard made with NSIS.

## Contact

Sasanka Boruah, VU3INI: hamvu3ini@gmail.com
