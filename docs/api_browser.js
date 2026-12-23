// The hosted demo has no server. It runs the project's own Python files inside the browser,
// in worker.js. Nothing here makes a scheduling decision.
const PYTHON = {base: "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/", packages: ["fastapi"], ending: ""};
const PYTHON_FILES = ["elevator.py", "scheduler.py", "building.py", "traffic.py", "main.py"];
const engineName = document.getElementById("engine");
const worker = new Worker("worker.js", {type: "module"});
const replies = {};
let nextId = 1, started, failed;
const ready = new Promise((resolve, reject) => { started = resolve; failed = reject; });

worker.onerror = () => failed(new Error("worker"));
worker.onmessage = ({data}) => {
  if (data.progress) document.getElementById("message").textContent = data.progress;
  else if (data.failed) { console.warn(data.failed); failed(new Error(data.failed)); }
  else if (data.ready) { engineName.textContent = data.ready + ", running in your browser"; started(); }
  else { replies[data.id]({status: data.status, body: data.body}); delete replies[data.id]; }
};

async function request(method, path, body) {
  await ready;
  return new Promise(resolve => {
    replies[nextId] = resolve;
    worker.postMessage({id: nextId++, method, path, body: body ? JSON.stringify(body) : ""});
  });
}

(async () => {
  try {
    const files = {};
    for (const name of PYTHON_FILES) {
      const reply = await fetch("python/" + name + PYTHON.ending);
      if (!reply.ok) throw new Error(name + " is missing");
      files[name] = await reply.text();
    }
    const packages = PYTHON.packages.map(p => p.endsWith(".whl") ? new URL(p, document.baseURI).href : p);
    worker.postMessage({start: {pyodide: new URL(PYTHON.base, document.baseURI).href, packages, files}});
  } catch (error) { failed(error); }
})();
