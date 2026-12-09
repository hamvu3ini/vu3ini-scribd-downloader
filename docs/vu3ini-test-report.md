# vu3ini-test report: VU3INI Scribd Downloader 1.0.0
Date: 2026-12-09   Result: PASS WITH NOTES

## Fixed during testing
| Issue | Reference | Where | Fix |
| --- | --- | --- | --- |
| Worker threads called Tk (`root.after`) from outside the main thread, which crashed the GPU check with "main thread is not in main loop" | Design: thread safety | gui.py, dialogs.py | All thread results now go through a queue that the Tk thread drains |
| The DOCX image fetcher in the engine would open any URL scheme, including file:// | CWE-918 / CWE-22, A01 | engine fetch_image_bytes | Wrapped so only http, https and data: URLs are fetched; covered by a test |
| A "Document not found" failure was retried and redone on the CPU, wasting about 60 s | Performance | worker.py | Final errors (not found, bot check, wrong password) now stop at once |
| Queue showed the engine's first error line instead of the reason | Usability | worker.py, runner.py | Runner forwards the full message; queue shows the "Reason:" text |
| taskkill was called by bare name (could resolve to a planted exe) | CWE-426 | worker.py | Full path under %SystemRoot%\System32 |
| Any file path in history could be opened with its default program | CWE-73 | gui.py | Only folders and .pdf/.txt/.docx/.png/.html/.log are opened |
| Global `*Font` option overrode the ttk title style | Design | ui_common.py | Font option limited to classic Tk widgets |
| Read-only combo boxes unreadable in the dark theme | Design | ui_common.py | Added readonly colour map |
| GPU label clipped in Settings > Compute | Design | dialogs.py | Spans two columns |
| Unused imports, exceptions raised without `from` | Hygiene | gui.py, splash.py, dialogs.py | Removed / fixed (ruff clean) |

## Open issues
| Issue | Severity | Reference | Where | Suggested fix |
| --- | --- | --- | --- | --- |
| An engine downloaded by "Check for updates" is code from the upstream GitHub project and is run as-is after a syntax and structure check | Medium | A08 Software and data integrity | updates.py | It is opt-in, asks first, and can be rolled back. Pin to a reviewed commit hash if you want stricter control |
| The updated engine lives in %LOCALAPPDATA%, writable by the same Windows user | Low | CWE-427 | config.py | Same privilege as the user, so no escalation; acceptable for a personal app |
| Engine is one 3,138-line file | Low | Design: big ball of mud | engine/scribd-downloader.py | Upstream code, kept unchanged so updates stay drop-in |

## Checks run
| Stage | Check | Result |
| --- | --- | --- |
| 1 | quick_scan.py over the app folder | 1 High, 1 Medium, 6 Low candidates; all reviewed (see false positives) |
| 1 | bandit | Only subprocess-module notices (all argument lists, shell=False) and urlopen in the host-restricted updater |
| 1 | ruff (E, F, W, B) | Clean after fixes |
| 1 | pip-audit on the 14 pinned packages | No known vulnerabilities |
| 2 | Manual review: input entry points (pasted links, links file, settings JSON, update download, engine stdout) | Links validated by the engine's host check, length-capped at 2048, 5,000-link and 5 MB file caps; settings clamped and type-checked |
| 2 | Manual review: paths | Output names stripped of Windows-illegal characters, reserved names (CON, NUL...) prefixed, cut to 120 chars; ..%2F in a link stays inside the output folder (tested) |
| 2 | Manual review: secrets | secret_password redacted in log, queue, history and log files |
| 2 | Manual review: processes | One child process per document, argument lists only, killed as a tree on cancel |
| 3 | Upstream engine unit tests | 121 passed, 1 live test skipped |
| 3 | App unit and integration tests (tests/test_app.py) | 28 passed |
| 3 | End-to-end against a local mock of Scribd's viewer, real engine and real Chrome 158 | PDF (page count checked), TXT (page markers, Assamese text), DOCX all correct |
| 3 | Unicode and symbols in the output folder (অসম গান & out) | Pass |
| 3 | Not-found document, debug files on and off, missing Chrome binary | Clean failure messages, no retries for final errors |
| 3 | GPU out-of-memory simulation | Auto mode redoes the document on CPU; GPU-only mode fails without fallback |
| 3 | Parallel jobs in "Both" mode (2 workers, 3 documents) | All saved, GPU and CPU used together |
| 3 | Cancel during a batch | Running job killed, waiting jobs marked Cancelled |
| 3 | GUI under Xvfb: splash 4 x 3 inch (384 x 288 px at 96 dpi), stays open until OK, main window, queue, settings tabs, searchable help, About with email, self-test, dark theme | All pass, screenshots reviewed |
| 3 | Performance: 500-page mock document to PDF + TXT | 41.7 s, 500 pages, 10.7 MB PDF; UI stays responsive since work runs in a child process |
| 3 | Windows runtime: every DLL import of every .exe/.dll/.pyd resolved statically | All resolve to bundled files or standard Windows system DLLs |
| 3 | Bundled ChromeDriver checked against Google's official build | SHA-256 identical |

## Checks not run
| Check | Why | How Sasanka can run it |
| --- | --- | --- |
| Install, start and uninstall on real Windows | This workspace is Linux and Wine would not start here | Run the setup on the RTX 5060 PC, start the app, then Tools > Run self-test. Every line should say PASS. Uninstall from Start menu afterwards |
| Live download from scribd.com | scribd.com is not reachable from this workspace | Paste one document link you own or that is openly licensed, tick PDF, DOCX and TXT, click Start |
| Real NVIDIA GPU rendering | No GPU here | Settings > Compute > GPU only, download one document, check the Device column says GPU |
| Splash rounded corners | Transparency keying is Windows-only; Linux showed square corners | Look at the start screen on Windows |
| Peak RAM on Windows | Measured only on Linux (sum of process RSS, which overcounts shared memory) | Watch Task Manager during a long document |

## False positives
| Finding | Why it is safe |
| --- | --- |
| innerHTML in extension/content/button.js | Static template with no interpolated values, inside a closed shadow root |
| open(filename) in the engine PDF stream writer | Filename comes from our sanitised base name and chosen output folder, not from the web page |
| while True loops (gui.py, worker.py, engine) | Each drains a queue with get_nowait and breaks on Empty, or waits with a timeout |
| bandit B603/B404 subprocess | Fixed executables, argument lists, shell=False |
| bandit B310 urlopen in updates.py | Only https to raw.githubusercontent.com and api.github.com, enforced before the call; 5 MB cap and 20 s timeout |
