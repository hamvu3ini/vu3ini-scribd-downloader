"""Help text shown in Help > Contents. Sections start with '## '."""

from .texts import APP_NAME, EMAIL

HELP = f"""## Welcome
{APP_NAME} saves documents from Scribd links as PDF, Word (DOCX) or plain text (TXT) files on your computer. It runs its own copy of Chrome in the background, opens each document the way a browser would, and prints or reads the pages. Everything it needs is installed with it, so it works without installing Python, Chrome or anything else.

Please use it only for documents you have the right to save. See Help > Terms of Use.

## Quick start
1. Copy a Scribd document link from your browser, for example https://www.scribd.com/document/123456789/Some-Title
2. Click Paste (or press Ctrl+V in the links box). You can paste many links, one per line.
3. Tick the formats you want: PDF, DOCX, TXT.
4. Check the output folder, or click Browse to choose another one.
5. Click Start download. Each link appears in the queue with its own progress.
6. When a document is finished, double-click its row to open the file, or right-click for more choices.

## Links that work
Document links from scribd.com and its language sites (de.scribd.com, es.scribd.com and so on). These all work:
https://www.scribd.com/document/123456789/Title
https://www.scribd.com/doc/123456789/Title
scribd.com/document/123456789
https://www.scribd.com/document/123456789/Title?secret_password=AbC123
Private shared links keep their secret_password. The app never writes the password into the log or history; it shows REDACTED instead.
Book, audiobook, profile and search pages are not documents and are refused. Links from other websites are refused too, including lookalikes such as scribd.com.example.net.
The same document pasted twice is downloaded once.

## Loading links from a file
File > Load links from file reads a .txt file with one link per line. Lines starting with # are ignored. The file may hold up to 5,000 links.

## Output formats
PDF: a faithful copy, each Scribd page printed as one PDF page at its own size.
DOCX: an editable Word document rebuilt from the page text, with fonts, sizes, colours, lists, columns and images. Complex magazine layouts and tables may need some touch-ups in Word.
TXT: the plain text, with a ===== Page N ===== line before each page. Scanned documents that contain only pictures have no text, so TXT will be mostly empty (no OCR is done).
DOCX and TXT need the page text, so choosing them adds a little time. All formats come from a single visit to the document.

## The queue
Each row shows the document, its status, pages done, the device used (GPU or CPU), and the time taken.
Statuses: Waiting, Starting, Loading, Printing, Reading, Merging, Writing DOCX, Done, Failed, Skipped, Cancelled.
Double-click a finished row to open its first file. Right-click a row to open the file, open its folder, copy the link, retry it or remove it.
Cancel stops all running and waiting documents. Files already finished are kept.

## Compute device: CPU, GPU or both
The heavy work in this app is Chrome drawing and printing pages. Settings > Compute decides how Chrome does that:
Auto: try hardware (GPU) rendering first. If Chrome's GPU process fails or runs out of memory, the same document is redone on the CPU automatically.
CPU only: software rendering. The safest choice and the original behaviour of the engine.
GPU only: hardware rendering on your NVIDIA (or other) graphics card, no fallback.
Both at once: with two or more parallel jobs, half the jobs use the GPU and half use the CPU at the same time; GPU jobs still fall back to CPU on failure.
Honest note: for most documents the speed is limited by the network and by Chrome printing pages one at a time, so the GPU gives a modest gain at best. Parallel jobs help more with long lists of links.
The status bar shows any NVIDIA card found through nvidia-smi.

## Parallel jobs
Settings > Compute > Parallel documents runs 1 to 4 documents at the same time. Each Chrome copy can use 1.5 to 2.5 GB of memory on large documents, so raise this only if your PC has plenty of RAM. On a 16 GB PC, 2 is a sensible maximum.

## Settings
Tools > Settings (Ctrl+,) has every option, grouped in tabs.
General: output folder, default formats, file name pattern and date format, what to do when a file already exists, a subfolder per document, open the folder when done, sound, history and debug files.
Compute: device, parallel documents, retries, show the browser window, custom Chrome or ChromeDriver, temporary folder.
Engine: page batch size, page loading concurrency, time limits for loading, the viewer and printing.
Appearance: theme (VU3INI Light, VU3INI Dark, High Contrast), interface font and size, log font and size, log time format.
Updates: check on start, check now, restore the bundled engine.
Restore defaults puts every option back the way it was after installation.

## File names
Patterns use {{title}}, {{id}} and {{date}}. {{title}} comes from the link, {{id}} is Scribd's document number, {{date}} is today in the date format you pick. Characters Windows does not allow are replaced with _, names are cut to 120 characters, and reserved names such as CON or NUL get a leading _.
When a file already exists you can keep both (a number is added, like Report (2).pdf), overwrite it, or skip the document.

## Large documents
Very long or image-heavy documents work in batches so memory stays bounded. If Chrome runs out of memory, lower Engine > Page batch size (try 4). If pages load slowly or come out blank, raise Engine > Page load time limit (try 300). If printing a huge document times out, raise Engine > Print time limit.
Make sure the drive with the temporary folder has free space at least twice the size of the finished PDF.

## When a download fails
The queue shows the reason and the log has the details. Common reasons:
Bot check (Cloudflare): Scribd thinks the connection is automated. Usual on VPN, office or data-centre networks. Try a home connection, wait a while, or turn on Compute > Show browser window.
Access denied: Scribd blocked the network. Same remedies.
Document not found: it was deleted or made private.
secret_password may be wrong: copy the full shared link again.
Viewer did not load any pages: the network is slow. Raise Engine > Viewer wait time.
With Keep debug files on, a screenshot and the HTML Scribd served are saved next to the output as scribd-debug-<id>.png and .html.
Some documents are protected and print as blank pages. The app does not and will not work around such protection.

## Working offline
The app, Python, all libraries and Chrome are installed locally, so it starts and runs without internet. Downloading a document of course needs internet, because the document is on Scribd. Internet is also used when you choose to check for updates.

## Updates
Tools > Check for updates looks for two things:
A newer download engine from the open-source project on GitHub. You see what will change and decide whether to install it. If the new engine misbehaves, Settings > Updates > Restore bundled engine puts the original back.
A newer release of this app on the author's GitHub page, which opens in your browser if one exists.
Nothing updates on its own.

## The Chrome extension
The engine's project also has a Chrome extension that adds a Download button to Scribd pages. A copy is installed with the app. Tools > Chrome extension opens its folder and shows the steps to load it in Chrome or Edge (Developer mode > Load unpacked).

## History and logs
With Keep history on, each finished or failed document is added to Tools > History. Secret passwords are never stored. The log of the current session is in the lower pane; Save log writes it to a file. Older logs are in the logs folder (Tools > Open data folder).

## Keyboard shortcuts
Ctrl+V paste links (in the links box), Ctrl+Enter start, Esc cancel, Ctrl+O load links from file, Ctrl+, settings, Ctrl+H history, F1 help, Ctrl+F search in help, Ctrl+Q exit.

## Uninstalling
Use Start > {APP_NAME} > Uninstall, or Windows Settings > Apps. Your downloaded files are never removed. The uninstaller asks whether to remove your settings and history too.

## Privacy
The app sends nothing anywhere except to Scribd (to open the documents you ask for) and to GitHub (only when you check for updates). There is no tracking and no account.

## Terms of use
The app is for personal use only, and you alone are responsible for how you use it. The full terms are under Help > Terms of Use. You accept them each time you click I Agree on the start screen.

## Contact
Questions and bug reports: {EMAIL}
"""
