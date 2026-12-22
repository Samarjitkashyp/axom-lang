"use strict";

const path = require("path");
const { execFile, spawn } = require("child_process");

let client = null;
let outputChannel = null;
let statusBarItem = null;
const activeProcesses = new Set();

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

function getActiveAxomFile(vscode) {
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.document.languageId !== "axom") {
    vscode.window.showWarningMessage("Open an AXOM (.ax) file first.");
    return null;
  }
  return editor;
}

function runCliProcess(vscode, subcommand, extraArgs) {
  const { pythonPath } = getConfig(vscode);
  const args = ["-m", "axom", subcommand, ...(extraArgs || [])];
  const filePath = extraArgs && extraArgs.find((arg) => path.isAbsolute(arg) && /\.ax$/i.test(arg));
  const workspaceFolder = filePath
    ? vscode.workspace.getWorkspaceFolder(vscode.Uri.file(filePath))
    : vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders[0];
  const cwd = workspaceFolder
    ? workspaceFolder.uri.fsPath
    : filePath
      ? path.dirname(filePath)
      : process.cwd();
  outputChannel.show(true);
  log(`Running: python -m axom ${subcommand}`);
  const child = spawn(pythonPath, args, { cwd, windowsHide: true, shell: false });
  activeProcesses.add(child);
  child.stdout.on("data", (chunk) => outputChannel.append(chunk.toString()));
  child.stderr.on("data", (chunk) => outputChannel.append(chunk.toString()));
  child.on("error", (err) => {
    activeProcesses.delete(child);
    log(`Could not start AXOM command: ${err.message}`);
    vscode.window.showErrorMessage(`AXOM command start nahi hua: ${err.message}`);
  });
  child.on("exit", (code, signal) => {
    activeProcesses.delete(child);
    log(`AXOM ${subcommand} finished (code ${code === null ? "n/a" : code}${signal ? `, ${signal}` : ""}).`);
  });
}

function stopProcesses() {
  for (const child of activeProcesses) {
    try {
      child.kill();
    } catch (_) {
      // Process may already have exited.
    }
  }
  activeProcesses.clear();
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
  const formattedVersion = doc.version;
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
        // Fall back to a direct process launch so the user can inspect output.
        runCliProcess(vscode, "format", [filePath]);
        return;
      }
      if (stdout && stdout.trim()) {
        log(stdout.trim());
      }
      try {
        if (doc.version === formattedVersion) {
          const formattedText = (await vscode.workspace.fs.readFile(doc.uri)).toString();
          const fullRange = new vscode.Range(
            doc.positionAt(0),
            doc.positionAt(doc.getText().length)
          );
          if (formattedText !== doc.getText()) {
            await editor.edit((edit) => edit.replace(fullRange, formattedText));
          }
        }
      } catch (refreshErr) {
        log(`Could not refresh formatted document: ${refreshErr.message}`);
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
      runCliProcess(vscode, "run", [editor.document.uri.fsPath]);
    }),

    vscode.commands.registerCommand("axom.build", async () => {
      const editor = vscode.window.activeTextEditor;
      if (editor && editor.document.languageId === "axom") {
        if (editor.document.isDirty) {
          await editor.document.save();
        }
        runCliProcess(vscode, "build", [editor.document.uri.fsPath]);
      } else {
        runCliProcess(vscode, "build", []);
      }
    }),

    vscode.commands.registerCommand("axom.dev", async () => {
      const editor = vscode.window.activeTextEditor;
      if (editor && editor.document.languageId === "axom") {
        if (editor.document.isDirty) {
          await editor.document.save();
        }
        runCliProcess(vscode, "dev", [editor.document.uri.fsPath]);
      } else {
        runCliProcess(vscode, "dev", []);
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
      runCliProcess(vscode, "check", [editor.document.uri.fsPath]);
    }),

    vscode.commands.registerCommand("axom.format", async () => {
      await formatActiveDocument(vscode);
    }),

    vscode.commands.registerCommand("axom.restartLsp", async () => {
      log("Restarting AXOM Language Server...");
      await startLanguageClient(vscode, context);
      vscode.window.showInformationMessage("AXOM Language Server restart requested.");
    }),

    vscode.commands.registerCommand("axom.stop", () => {
      stopProcesses();
      vscode.window.setStatusBarMessage("AXOM: active process stopped", 2500);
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

  context.subscriptions.push({ dispose: stopProcesses });

  log("AXOM LANG extension activated.");
  updateStatusBar("AXOM", "AXOM LANG (click to restart Language Server)");

  registerCommands(vscode, context);
  startLanguageClient(vscode, context);
}

function deactivate() {
  stopProcesses();
  return stopLanguageClient();
}

module.exports = { activate, deactivate };
