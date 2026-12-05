// Minimal Node.js HTTP server for the transport-only live comparison.
// Node's maxHeaderSize path emits an actual HTTP 431 before the handler runs.
const http = require("http");

const port = Number(process.env.PORT || 8080);
const maxHeaderSize = Number(process.env.MAX_HEADER_SIZE || 8192);

const server = http.createServer({ maxHeaderSize }, (req, res) => {
  if (req.url !== "/resource") {
    res.writeHead(404, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: "not_found" }));
    return;
  }

  if (req.method === "GET" && !req.headers["x-payment"]) {
    res.writeHead(402, { "Payment-Required": "exact", "Content-Length": "0" });
    res.end();
    return;
  }

  if (req.headers["x-payment"]) {
    // The parser already enforced maxHeaderSize.  Drain the request before
    // responding so that ordinary-sized header requests remain keep-alive safe.
    req.resume();
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, verification: "transport_only" }));
    return;
  }

  let body = "";
  req.setEncoding("utf8");
  req.on("data", (chunk) => {
    body += chunk;
  });
  req.on("end", () => {
    if (!body) {
      res.writeHead(402, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: "payment_required" }));
      return;
    }
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, verification: "transport_only" }));
  });
});

server.on("clientError", (error, socket) => {
  if (error.code === "HPE_HEADER_OVERFLOW") {
    socket.end(
      "HTTP/1.1 431 Request Header Fields Too Large\r\n" +
        "Connection: close\r\n" +
        "Content-Length: 0\r\n\r\n",
    );
  } else {
    socket.destroy();
  }
});

server.listen(port, "0.0.0.0");
