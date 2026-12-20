"use strict";

const path = require("path");
const { execFile } = require("child_process");

let client = null;
let outputChannel = null;
let statusBarItem = null;
let terminal = null;

function getVscode() {
  return require("vscode");
}

function loadLanguageClient() {
  try {
    return require("vscode-languageclient/node");
  } catch (_) {
    return null;
  }
}

function getConfig(vscode) {
  const cfg = vscode.workspace.getConfiguration("axom.lsp");
  return {
    enabled: cfg.get("enabled", true),
    pythonPath: cfg.get("pythonPath", "python"),
  };
}

function log(message) {
  if (outputChannel) {
    const ts = new Date().toISOString();
    outputChannel.appendLine(`[${ts}] ${message}`);
  }
}

function updateStatusBar(text, tooltip) {
  if (!statusBarItem) {
    return;
  }
  statusBarItem.text = text;
  statusBarItem.tooltip = tooltip;
  statusBarItem.show();
}

function quoteArg(arg) {
  if (process.platform === "win32") {
    return `"${String(arg).replace(/"/g, '\\"')}"`;
  }
  return `'${String(arg).replace(/'/g, "'\\''")}'`;
}

function getOrCreateTerminal(vscode) {
  if (!terminal || terminal.exitStatus !== undefined) {
    terminal = vscode.window.createTerminal("AXOM LANG");
  }
  return terminal;
}

function getActiveAxomFile(vscode) {
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.document.languageId !== "axom") {
    vscode.window.showWarningMessage("Open an AXOM (.ax) file first.");
    return null;
  }
  return editor;
}

function runInTerminal(vscode, subcommand, extraArgs) {
  const { pythonPath } = getConfig(vscode);
  const args = ["-m", "axom", subcommand, ...(extraArgs || [])];
  const cmd = [quoteArg(pythonPath), ...args.map(quoteArg)].join(" ");
  const term = getOrCreateTerminal(vscode);
  term.show(true);
  term.sendText(cmd);
  log(`Executed in terminal: ${cmd}`);
}

async function formatActiveDocument(vscode) {
  const editor = getActiveAxomFile(vscode);
  if (!editor) {
    return;
  }
  const doc = editor.document;
  const { pythonPath } = getConfig(vscode);

  if (doc.isDirty) {
    await doc.save();
  }

  const filePath = doc.uri.fsPath;
  execFile(
    pythonPath,
    ["-m", "axom", "format", filePath],
    { cwd: path.dirname(filePath) },
    async (err, stdout, stderr) => {
      if (err) {
        log(`Format failed via execFile: ${err.message}`);
        if (stderr) {
          log(stderr.trim());
        }
        // Fallback to integrated terminal so the user can see output directly
        runInTerminal(vscode, "format", [filePath]);
        return;
      }
      if (stdout && stdout.trim()) {
        log(stdout.trim());
      }
      updateStatusBar("$(check) AXOM", "AXOM LANG: Document formatted");
      vscode.window.setStatusBarMessage("AXOM: Document formatted", 2500);
    }
  );
}

async function stopLanguageClient() {
  if (client) {
    const oldClient = client;
    client = null;
    try {
      await oldClient.stop();
      log("AXOM Language Server stopped.");
    } catch (err) {
      log(`Error stopping AXOM Language Server: ${err.message}`);
    }
  }
}

async function startLanguageClient(vscode, context) {
  const { enabled, pythonPath } = getConfig(vscode);
  if (!enabled) {
    log("AXOM Language Server is disabled via axom.lsp.enabled.");
    updateStatusBar("$(circle-slash) AXOM", "AXOM LANG LSP disabled (click to restart)");
    return;
  }

  const lc = loadLanguageClient();
  if (!lc) {
    log(
      "Optional dependency 'vscode-languageclient' is not installed. " +
        "LSP features (diagnostics, autocomplete, hover, color swatches) are unavailable, " +
        "but syntax highlighting, snippets, and all AXOM CLI commands remain active. " +
        "Run `npm install vscode-languageclient` inside the extension directory to enable LSP."
    );
    updateStatusBar(
      "$(info) AXOM",
      "AXOM LANG active (install vscode-languageclient to enable LSP)"
    );
    return;
  }

  await stopLanguageClient();

  const serverOptions = {
    command: pythonPath,
    args: ["-m", "axom", "lsp"],
    options: {
      env: Object.assign({}, process.env, { PYTHONUNBUFFERED: "1" }),
    },
  };

  const clientOptions = {
    documentSelector: [{ scheme: "file", language: "axom" }],
    outputChannel,
    synchronize: {
      fileEvents: vscode.workspace.createFileSystemWatcher("**/*.ax"),
    },
  };

  try {
    client = new lc.LanguageClient(
      "axomLsp",
      "AXOM LANG Language Server",
      serverOptions,
      clientOptions
    );
    updateStatusBar("$(sync~spin) AXOM", "Starting AXOM LANG Language Server...");
    await client.start();
    log(`AXOM Language Server started using '${pythonPath} -m axom lsp'.`);
    updateStatusBar("$(check) AXOM", "AXOM LANG Language Server running (click to restart)");
    context.subscriptions.push({ dispose: () => stopLanguageClient() });
  } catch (err) {
    client = null;
    log(`Failed to start AXOM Language Server: ${err.message}`);
    updateStatusBar("$(error) AXOM", "AXOM LANG LSP failed to start (click to restart)");
  }
}

function registerCommands(vscode, context) {
  context.subscriptions.push(
    vscode.commands.registerCommand("axom.run", async () => {
      const editor = getActiveAxomFile(vscode);
      if (!editor) {
        return;
      }
      if (editor.document.isDirty) {
        await editor.document.save();
      }
      runInTerminal(vscode, "run", [editor.document.uri.fsPath]);
    }),

    vscode.commands.registerCommand("axom.build", async () => {
      const editor = vscode.window.activeTextEditor;
      if (editor && editor.document.languageId === "axom") {
        if (editor.document.isDirty) {
          await editor.document.save();
        }
        runInTerminal(vscode, "build", [editor.document.uri.fsPath]);
      } else {
        runInTerminal(vscode, "build", []);
      }
    }),

    vscode.commands.registerCommand("axom.dev", async () => {
      const editor = vscode.window.activeTextEditor;
      if (editor && editor.document.languageId === "axom") {
        if (editor.document.isDirty) {
          await editor.document.save();
        }
        runInTerminal(vscode, "dev", [editor.document.uri.fsPath]);
      } else {
        runInTerminal(vscode, "dev", []);
      }
    }),

    vscode.commands.registerCommand("axom.check", async () => {
      const editor = getActiveAxomFile(vscode);
      if (!editor) {
        return;
      }
      if (editor.document.isDirty) {
        await editor.document.save();
      }
      runInTerminal(vscode, "check", [editor.document.uri.fsPath]);
    }),

    vscode.commands.registerCommand("axom.format", async () => {
      await formatActiveDocument(vscode);
    }),

    vscode.commands.registerCommand("axom.restartLsp", async () => {
      log("Restarting AXOM Language Server...");
      await startLanguageClient(vscode, context);
      vscode.window.showInformationMessage("AXOM Language Server restart requested.");
    })
  );
}

function activate(context) {
  let vscode;
  try {
    vscode = getVscode();
  } catch (_) {
    return;
  }

  outputChannel = vscode.window.createOutputChannel("AXOM LANG");
  statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
  statusBarItem.command = "axom.restartLsp";
  context.subscriptions.push(outputChannel, statusBarItem);

  context.subscriptions.push(
    vscode.window.onDidCloseTerminal((closed) => {
      if (closed === terminal) {
        terminal = null;
      }
    })
  );

  log("AXOM LANG extension activated.");
  updateStatusBar("AXOM", "AXOM LANG (click to restart Language Server)");

  registerCommands(vscode, context);
  startLanguageClient(vscode, context);
}

function deactivate() {
  return stopLanguageClient();
}

module.exports = { activate, deactivate };
