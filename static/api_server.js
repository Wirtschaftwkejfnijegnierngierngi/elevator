// Talks to the Python server. Each visitor has their own pair of buildings.
const visitor = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
async function request(method, path, body) {
  const headers = {"Content-Type": "application/json", "X-Visitor": visitor};
  const reply = await fetch(path, {method, headers, body: body && JSON.stringify(body)});
  return {status: reply.status, body: await reply.text()};
}
document.getElementById("engine").textContent = "Python server, FastAPI";
