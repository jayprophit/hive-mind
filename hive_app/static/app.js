(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function getJSON(url) {
    return fetch(url, { headers: { "Accept": "application/json" } }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  getJSON("/api/health").then(function (h) {
    var el = $("health");
    el.textContent = h.status + " · " + h.platform;
    el.classList.add("ok");
  }).catch(function (e) { $("health").textContent = "offline: " + e.message; });

  getJSON("/api/benchmark").then(function (b) {
    if (!b.available) { $("bench-summary").textContent = "No benchmark report yet."; return; }
    $("bench-summary").textContent = "Criteria " + b.criteria_passed + "/" + b.criteria_total +
      " · measured " + b.total_ms + " ms";
    var wrap = $("areas");
    wrap.innerHTML = "";
    (b.areas || []).forEach(function (a) {
      var row = document.createElement("div");
      row.className = "area";
      row.innerHTML = "<span>" + esc(a.area) + "</span><span class=\"stars\">" +
        "⭐".repeat(a.stars) + " " + a.stars + "/5</span>";
      wrap.appendChild(row);
    });
  }).catch(function () { $("bench-summary").textContent = "benchmark endpoint unavailable"; });

  getJSON("/api/knowledge/stats").then(function (s) {
    var c = s.counts || {};
    $("kb-stats").textContent = "documents " + c.documents + " · chunks " + c.chunks +
      " · facts " + c.facts + " · integrity " + s.integrity;
  }).catch(function () { $("kb-stats").textContent = "knowledge DB unavailable"; });

  getJSON("/api/stack").then(function (d) {
    var s = d.stack || {};
    $("stack-meta").textContent = s.name + " " + s.version + " · " + d.component_count + " components";
    var body = document.querySelector("#stack-table tbody");
    body.innerHTML = "";
    (s.components || []).forEach(function (comp) {
      var tr = document.createElement("tr");
      tr.innerHTML = "<td><strong>" + esc(comp.label || comp.id) + "</strong><br><span class=\"muted\">" +
        esc(comp.id) + "</span></td><td>" + esc(comp.role || "") + "</td><td>" +
        (comp.required === "true" ? "yes" : "optional") + "</td>";
      body.appendChild(tr);
    });
  }).catch(function () { $("stack-meta").textContent = "stack definition unavailable"; });

  getJSON("/api/federation").then(function (f) {
    $("federation").textContent = f.protocol_version + " · " + f.mode + " · capabilities: " +
      (f.capabilities || []).join(", ");
  }).catch(function () { $("federation").textContent = "federation info unavailable"; });

  $("search-form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    var q = $("search-q").value.trim();
    var out = $("results");
    out.innerHTML = "";
    if (!q) return;
    getJSON("/api/knowledge/search?q=" + encodeURIComponent(q) + "&limit=8").then(function (r) {
      if (!r.results.length) {
        out.innerHTML = "<li class=\"muted\">No matches.</li>";
        return;
      }
      r.results.forEach(function (hit) {
        var li = document.createElement("li");
        li.innerHTML = "<div>" + esc(hit.snippet) + "</div><div class=\"path\">" +
          esc(hit.path) + (hit.heading ? " · " + esc(hit.heading) : "") + "</div>";
        out.appendChild(li);
      });
    }).catch(function () { out.innerHTML = "<li class=\"muted\">Search unavailable.</li>"; });
  });
})();
