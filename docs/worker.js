// Runs the project's own Python files inside the browser, on Pyodide.
// main.py is not changed: FastAPI gets the same requests it would get from a server.
const BRIDGE = `
import json
import main

startup = main.app.router.lifespan_context(main.app)

async def request(method, path, body):
    """Hand one HTTP request to FastAPI and collect its reply."""
    content = body.encode()
    reply = {"status": 0, "body": b""}

    async def receive():
        return {"type": "http.request", "body": content, "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            reply["status"] = message["status"]
        elif message["type"] == "http.response.body":
            reply["body"] += message.get("body", b"")

    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "scheme": "http",
        "method": method, "path": path, "raw_path": path.encode(), "root_path": "", "query_string": b"",
        "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(content)).encode())],
        "client": ("browser", 0), "server": ("browser", 80),
    }
    await main.app(scope, receive, send)
    return json.dumps([reply["status"], reply["body"].decode()])
`;

let request;
onmessage = async ({data}) => {
  if (data.start) {
    try {
      postMessage({progress: "Starting Python. The first visit takes a few seconds"});
      const {loadPyodide} = await import(data.start.pyodide + "pyodide.mjs");
      const python = await loadPyodide({indexURL: data.start.pyodide});
      postMessage({progress: "Starting Python. Loading FastAPI"});
      await python.loadPackage(data.start.packages);
      postMessage({progress: "Starting Python. Filling the towers with people"});
      python.FS.mkdirTree("/project/static");
      for (const [name, code] of Object.entries(data.start.files)) python.FS.writeFile("/project/" + name, code);
      python.runPython("import sys; sys.path.insert(0, '/project')");
      python.FS.writeFile("/project/bridge.py", BRIDGE);
      await python.runPythonAsync("import bridge; await bridge.startup.__aenter__()");
      request = python.runPython("bridge.request");
      const version = python.runPython("import sys, fastapi; f'Python {sys.version.split()[0]}, FastAPI {fastapi.__version__}'");
      postMessage({ready: version});
    } catch (error) {
      postMessage({failed: String(error)});
    }
    return;
  }
  try {
    const [status, body] = JSON.parse(await request(data.method, data.path, data.body));
    postMessage({id: data.id, status, body});
  } catch (error) {
    postMessage({id: data.id, status: 500, body: JSON.stringify({detail: String(error)})});
  }
};
