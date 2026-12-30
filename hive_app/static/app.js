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

  getJSON("/api/collective").then(function (c) {
    $("collective-layers").textContent = Object.keys(c.layers || {}).length + " layers · " +
      c.authority_boundary;
    var b = c.reasoning_benchmark || {};
    $("collective-bench").textContent = "Collective reasoning fixture: individual accuracy " +
      Math.round((b.individual_accuracy || 0) * 100) + "% vs collective " +
      Math.round((b.collective_accuracy || 0) * 100) + "% (consensus is not proof)";
  }).catch(function () { $("collective-layers").textContent = "collective status unavailable"; });

  getJSON("/api/research?limit=3").then(function (r) {
    $("research-summary").textContent = r.atlas_entries + " atlas signals · " + r.stages.length +
      " workflow stages · " + r.proposals.length + " traceable proposals (all unverified)";
    var out = $("research-proposals");
    out.innerHTML = "";
    (r.proposals || []).forEach(function (p) {
      var li = document.createElement("li");
      li.innerHTML = "<div><span class=\"tag\">" + esc(p.status) + "</span><strong>" +
        esc(p.hypothesis) + "</strong></div><div class=\"path\">origin: " +
        esc(p.origin_signal) + " · " + esc(p.origin_source_ref) + " · score " +
        esc(p.evidence_score) + "</div>";
      out.appendChild(li);
    });
  }).catch(function () { $("research-summary").textContent = "research pipeline unavailable"; });

  getJSON("/api/governance").then(function (g) {
    $("governance").textContent = "Policy engine: " + Object.keys(g.mechanisms || {}).join(", ");
  }).catch(function () { $("governance").textContent = "governance unavailable"; });

  getJSON("/api/bridge").then(function (b) {
    $("bridge").textContent = b.service_id + " → " + b.bridge_interface.protocol +
      " · authority: " + b.bridge_interface.execution_authority;
  }).catch(function () { $("bridge").textContent = "bridge manifest unavailable"; });

  function renderAtlas(r) {
    var out = $("atlas-results");
    out.innerHTML = "";
    if (!r.results.length) { out.innerHTML = "<li class=\"muted\">No atlas entries match.</li>"; return; }
    r.results.forEach(function (e) {
      var li = document.createElement("li");
      li.innerHTML = "<div><span class=\"tag\">" + esc(e.domain) + " · " + esc(e.epistemic_status) +
        "</span><strong>" + esc(e.title) + "</strong> <span class=\"muted\">(" + esc(e.year) + ")" +
        "</span></div><div>" + esc(e.what_to_borrow) + "</div><div class=\"path\">Hive Mind: " +
        esc(e.hive_mind_application) + "</div><div class=\"path\">" + esc(e.source_ref) + "</div>";
      out.appendChild(li);
    });
  }

  function atlasSearch(domain) {
    var q = $("atlas-q").value.trim();
    var url = "/api/atlas/search?limit=12&domain=" + encodeURIComponent(domain || "") +
      "&q=" + encodeURIComponent(q);
    getJSON(url).then(renderAtlas).catch(function () {
      $("atlas-results").innerHTML = "<li class=\"muted\">Atlas unavailable.</li>";
    });
  }

  getJSON("/api/atlas/stats").then(function (s) {
    $("atlas-stats").textContent = s.title + " · " + s.entry_count + " signals across " +
      s.domain_count + " domains · schema " + s.schema;
    var sel = $("atlas-domain");
    sel.innerHTML = "<option value=\"\">All domains</option>";
    (s.domains || []).forEach(function (d) {
      var opt = document.createElement("option");
      opt.value = d.id;
      opt.textContent = d.label + " (" + d.count + ")";
      sel.appendChild(opt);
    });
    atlasSearch("");
  }).catch(function () { $("atlas-stats").textContent = "atlas unavailable"; });

  $("atlas-domain").addEventListener("change", function (ev) { atlasSearch(ev.target.value); });
  $("atlas-form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    atlasSearch($("atlas-domain").value);
  });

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
