"""Fixed texts: identity, credits, terms of use."""

APP_NAME = "VU3INI Scribd Downloader"
APP_VERSION = "1.0.0"
AUTHOR = "Sasanka Boruah"
CALLSIGN = "VU3INI"
EMAIL = "hamvu3ini@gmail.com"
AUTHOR_LINE = f"{AUTHOR} ({CALLSIGN})  |  {EMAIL}"
UPSTREAM_REPO = "https://github.com/themrsami/scribd-downloader"
APP_RELEASES_API = "https://api.github.com/repos/hamvu3ini/vu3ini-scribd-downloader/releases/latest"
APP_RELEASES_PAGE = "https://github.com/hamvu3ini/vu3ini-scribd-downloader/releases"
TERMS_VERSION = "1.0"

# (name, what it does here, creators, licence)
CREDITS = [
    ("scribd-downloader", "the download engine this app is built around",
     "Usama Nazir (themrsami / fullstackusama), with contributions from rust-cpp and HBaz92",
     "MIT (as stated in the project README)"),
    ("Python 3.12", "the language and runtime",
     "Guido van Rossum and the Python Software Foundation", "PSF License"),
    ("Tcl/Tk 8.6 and tkinter", "the windows, buttons and menus",
     "John Ousterhout and the Tcl Core Team", "Tcl/Tk License (BSD-style)"),
    ("Selenium", "drives the browser",
     "Jason Huggins, Simon Stewart and the Selenium project / Software Freedom Conservancy",
     "Apache 2.0"),
    ("Chrome for Testing and ChromeDriver", "renders and prints the pages",
     "Google LLC and the Chromium authors", "BSD-style and Google Chrome terms"),
    ("chromedriver-py", "ships the matching ChromeDriver build",
     "Bree Bergeron (breuerfelix)", "Apache 2.0"),
    ("pypdf", "merges the printed pages into one PDF",
     "Mathieu Fenniak, Martin Thoma and contributors", "BSD 3-Clause"),
    ("python-docx", "writes the Word files",
     "Steve Canny and contributors", "MIT"),
    ("lxml", "XML engine used by python-docx",
     "Stefan Behnel and contributors, on libxml2 by Daniel Veillard", "BSD 3-Clause"),
    ("Pillow", "crops and checks page images",
     "Jeffrey A. Clark (Alex) and contributors, after PIL by Fredrik Lundh", "MIT-CMU"),
    ("trio, trio-websocket, outcome, sniffio", "async networking used by Selenium",
     "Nathaniel J. Smith, Mark E. Haase and the python-trio contributors", "MIT / Apache 2.0"),
    ("urllib3, certifi, idna, h11, wsproto, PySocks", "HTTP, certificates and sockets",
     "Andrey Petrov, Kenneth Reitz, Kim Davies, Nathaniel J. Smith, Benjamin Hodgson, Anorov and contributors",
     "MIT / MPL 2.0 / BSD"),
    ("websocket-client", "talks to Chrome over WebSocket",
     "Hiroki Ohtani, engn33r and contributors", "Apache 2.0"),
    ("attrs, sortedcontainers, typing_extensions, cffi, pycparser",
     "support libraries", "Hynek Schlawack, Grant Jenks, the Python typing team, Armin Rigo, Eli Bendersky and contributors",
     "MIT / Apache 2.0 / PSF / BSD"),
    ("pdf-lib", "PDF library used by the bundled Chrome extension",
     "Andrew Dillon and contributors", "MIT"),
    ("conda-forge", "built the Windows Python and Tcl/Tk packages bundled here",
     "the conda-forge community", "BSD 3-Clause (recipes)"),
    ("NSIS", "the setup wizard and uninstaller",
     "Nullsoft and the NSIS team", "zlib/libpng License"),
]


def credits_text():
    lines = ["Thank you to everyone whose work made this app possible:", ""]
    for name, role, who, lic in CREDITS:
        lines.append(f"{name}  ({role})")
        lines.append(f"    by {who}. Licence: {lic}.")
    lines.append("")
    lines.append("Full licence texts are in the 'licenses' folder where the app is installed.")
    return "\n".join(lines)


TERMS_OF_USE = f"""TERMS OF USE AND DISCLAIMER
{APP_NAME}, version {APP_VERSION}. Terms version {TERMS_VERSION}.

Please read these terms before using the software. By clicking "I Agree" or "OK", or by installing, opening or using {APP_NAME} ("the Software"), you confirm that you have read these terms, that you understand them, and that you accept and will abide by them. If you do not accept them, click "Decline", do not use the Software, and uninstall it.

1. Who provides the Software
The Software is a free, non-commercial utility put together by {AUTHOR} ({CALLSIGN}) ("the Author"). It packages the open-source project "scribd-downloader" and other third-party components listed in the credits. The Author is not affiliated with, endorsed by, sponsored by or connected to Scribd, Inc. or any of its affiliates. "Scribd" is a trademark of its owner and is mentioned only to describe what the Software works with.

2. Personal use only
The Software is licensed to you for your own personal, private, non-commercial use. You may not sell, rent, sub-license or use it to provide a service to others, and you may not use it for any commercial purpose.

3. You are solely responsible for how you use it
You alone decide which documents you open, save or convert, and you alone are responsible for that use and its consequences. Before you save any document you must make sure that you have the legal right to do so, for example because you are the author or rights holder, the rights holder has given permission, the document is in the public domain or under an open licence that allows it, or your use falls within an exception allowed by the law that applies to you. You agree to comply with all laws that apply to you, including the Copyright Act, 1957 and the Information Technology Act, 2000 of India, the copyright and computer laws of the country you are in, and the terms of service of Scribd and of any website you access.

4. What you must not do
You must not use the Software to infringe copyright or any other right of any person; to copy, share, publish, upload, sell or distribute documents you do not have the right to distribute; to circumvent any paywall, access control, digital rights management or other technological protection measure; to access private documents without the owner's permission; to collect personal data unlawfully; to overload, disrupt or harm any website or service; or for any unlawful, harmful or fraudulent purpose.

5. How the Software works
The Software opens a document in a web browser running on your own computer and saves what that browser displays. It does not contain any document, it does not host or distribute any content, and the Author has no knowledge of, or control over, which documents you choose to save. Documents remain the property of their owners.

6. No warranty
The Software is provided "AS IS" and "AS AVAILABLE", free of charge, without any warranty of any kind, express or implied, including any warranty of merchantability, fitness for a particular purpose, accuracy, non-infringement, or that it will work without errors or interruption. Websites change without notice and the Software may stop working at any time. You use it at your own risk.

7. Limitation of liability
To the maximum extent permitted by law, the Author and the authors of the third-party components shall not be liable for any direct, indirect, incidental, special, consequential or punitive damages, or for any loss of data, profits, goodwill or business, or for any claim, penalty, fine or legal proceedings, arising out of or connected with your use of, or inability to use, the Software or any document obtained with it, even if advised of the possibility of such damages.

8. Indemnity
You agree to defend, indemnify and hold harmless the Author from and against any claim, demand, loss, liability, damage, cost or expense (including reasonable legal fees) made by any third party or authority arising out of or related to your use or misuse of the Software, your breach of these terms, or your violation of any law or of the rights of any third party.

9. Third-party components
The Software includes open-source components that remain the property of their authors and are used under their own licences, which are included with the Software. Nothing in these terms limits the rights those licences give you in the components themselves.

10. Updates and internet use
The Software works offline. It connects to the internet only to open the documents you ask for, and to check for updates when you choose. Updated engine code comes from the third-party open-source project, not from the Author, and you install it at your own discretion.

11. Termination
Your permission to use the Software ends automatically if you break these terms. You must then stop using it and delete it.

12. Governing law
These terms are governed by the laws of India. Subject to any rights you have under mandatory consumer protection law, the courts at Guwahati, Assam, India shall have exclusive jurisdiction over any dispute arising from them.

13. General
If any part of these terms is held invalid or unenforceable, the rest stays in force. The Author may update these terms; updated terms will be shown when you next open the Software, and continued use means you accept them.

Contact: {EMAIL}

BY CLICKING "I AGREE" OR "OK" YOU CONFIRM THAT YOU ACCEPT THESE TERMS, THAT YOU WILL USE THE SOFTWARE FOR PERSONAL USE ONLY, AND THAT YOU ALONE ARE RESPONSIBLE FOR HOW YOU USE IT.
"""
