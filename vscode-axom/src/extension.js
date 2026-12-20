const { spawn } = require("child_process");

let client = null;

function activate(context) {
  let vscode;
  let lc;
  try {
    vscode = require("vscode");
    lc = require("vscode-languageclient/node");
  } catch (_) {
    return;
  }
  const cfg = vscode.workspace.getConfiguration("axom.lsp");
  if (!cfg.get("enabled", true)) {
    return;
  }
  const pythonCmd = cfg.get("pythonPath", "python");
  const serverOptions = {
    command: pythonCmd,
    args: ["-m", "axom", "lsp"],
  };
  const clientOptions = {
    documentSelector: [{ scheme: "file", language: "axom" }],
  };
  client = new lc.LanguageClient("axomLsp", "AXOM LANG LSP", serverOptions, clientOptions);
  client.start();
  context.subscriptions.push({ dispose: () => (client ? client.stop() : undefined) });
}

function deactivate() {
  if (client) {
    return client.stop();
  }
  return undefined;
}

module.exports = { activate, deactivate };
