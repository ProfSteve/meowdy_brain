(() => {
  "use strict";

  const state = {
    data: null,
    activeTab: "reflect",
    contextTags: [], // array of "facet:name"
    typeFilter: "",
    searchQuery: "",
    editingId: null,
    sim: { mood: "focused", energy: 3, minutes: 30, role: "" },
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 4500);
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
      ...opts,
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(body.error || `Request failed (${res.status})`);
    }
    return body;
  }

  function tagKey(t) {
    return `${t.facet}:${t.name}`;
  }

  async function loadBootstrap() {
    const data = await api("/api/bootstrap");
    state.data = data;

    if (data.latest_state) {
      const ls = data.latest_state;
      if (ls.mood) state.sim.mood = ls.mood;
      if (ls.energy_level) state.sim.energy = ls.energy_level;
      if (ls.available_minutes) state.sim.minutes = ls.available_minutes;
      state.sim.role = ls.current_location_role_code || "";
    }

    renderAll();
    if (state.contextTags.length || state.searchQuery || state.typeFilter) {
      await refreshLibraryAndNow();
    }
  }

  async function refreshLibraryAndNow() {
    const tagsParam = encodeURIComponent(state.contextTags.join(","));
    const qParam = encodeURIComponent(state.searchQuery.trim());
    const typeParam = encodeURIComponent(state.typeFilter);

    const [libRes, nowRes] = await Promise.all([
      api(`/api/items?tags=${tagsParam}&q=${qParam}&item_type=${typeParam}`),
      api(`/api/now?tags=${tagsParam}`),
    ]);

    renderLibraryList(libRes.items);
    renderNowList(nowRes.latest_state, nowRes.eligible_tasks, nowRes.blocked_tasks);
  }

  function renderAll() {
    const d = state.data;
    if (!d) return;

    document.body.dataset.mood = state.sim.mood || "neutral";

    // Header stats & badges
    $("#stat-inbox").textContent = d.counts.inbox;
    $("#stat-eligible").textContent = d.counts.eligible;
    $("#stat-completed").textContent = d.counts.completed;
    $("#badge-inbox").textContent = d.counts.inbox;
    $("#badge-eligible").textContent = d.counts.eligible;
    $("#badge-total").textContent = d.counts.total;

    renderSimBar();
    renderContextStack();
    renderTagTree();
    renderInbox();
    renderNowList(d.latest_state, d.eligible_tasks, d.blocked_tasks);
    renderLibraryList(d.all_items);
    renderPlans();
  }

  function renderSimBar() {
    const roles = state.data?.location_roles || [];
    const roleSel = $("#sim-role");
    roleSel.innerHTML = `<option value="">Any role</option>` + roles
      .map((r) => `<option value="${esc(r.code)}" ${state.sim.role === r.code ? "selected" : ""}>${esc(r.name)}</option>`)
      .join("");

    $("#sim-energy").value = String(state.sim.energy || 3);
    $$(".mood-chip").forEach((btn) => btn.classList.toggle("is-active", btn.dataset.mood === state.sim.mood));
    $$(".time-chip").forEach((btn) => btn.classList.toggle("is-active", Number(btn.dataset.min) === Number(state.sim.minutes)));
  }

  function renderContextStack() {
    const box = $("#context-pills");
    const clearBtn = $("#btn-clear-stack");
    if (!state.contextTags.length) {
      box.innerHTML = `<span class="muted small">Click tags below to narrow Library & Act Now.</span>`;
      clearBtn.hidden = true;
      return;
    }
    clearBtn.hidden = false;
    box.innerHTML = state.contextTags
      .map((k) => {
        const [facet, name] = k.split(":");
        return `<span class="tag-pill" data-facet="${esc(facet)}">${esc(facet)}:${esc(name)} <button type="button" data-pop-tag="${esc(k)}" aria-label="Remove tag">×</button></span>`;
      })
      .join("");
  }

  function renderTagTree() {
    const tags = state.data?.tags || [];
    const byFacet = new Map();
    const childrenMap = new Map();

    for (const t of tags) {
      if (t.parent_id) {
        if (!childrenMap.has(t.parent_id)) childrenMap.set(t.parent_id, []);
        childrenMap.get(t.parent_id).push(t);
      } else {
        if (!byFacet.has(t.facet)) byFacet.set(t.facet, []);
        byFacet.get(t.facet).push(t);
      }
    }

    const parentSel = $("#new-tag-parent");
    parentSel.innerHTML = `<option value="">No parent (root)</option>` + tags
      .map((t) => `<option value="${t.id}">${esc(t.facet)}:${esc(t.name)}</option>`)
      .join("");

    const tree = $("#tag-tree");
    if (!tags.length) {
      tree.innerHTML = `<p class="muted small">No tags yet. Create one above or use #tag during capture.</p>`;
      return;
    }

    const renderNode = (t, isChild = false) => {
      const k = tagKey(t);
      const active = state.contextTags.includes(k);
      const kids = childrenMap.get(t.id) || [];
      return `
        <button type="button" class="tag-node-btn ${isChild ? "is-child" : ""} ${active ? "is-active" : ""}" data-push-tag="${esc(k)}">
          <span>${isChild ? "↳ " : ""}${esc(t.name)}</span>
          <span class="tag-count">${t.item_count}</span>
        </button>
        ${kids.map((c) => renderNode(c, true)).join("")}
      `;
    };

    let html = "";
    for (const [facet, roots] of byFacet.entries()) {
      html += `<div class="tag-facet-group"><div class="tag-facet-title">${esc(facet)}</div>${roots.map((r) => renderNode(r, false)).join("")}</div>`;
    }
    tree.innerHTML = html;
  }

  function renderTagPills(tags) {
    if (!tags || !tags.length) return "";
    return tags
      .map((t) => `<span class="tag-pill" data-facet="${esc(t.facet)}">${esc(t.facet)}:${esc(t.name)}</span>`)
      .join("");
  }

  function renderTriageForm(item) {
    const d = state.data;
    const itemTagIds = new Set((item.tags || []).map((t) => t.id));
    const tcOpts = `<option value="">None</option>` + d.task_classes
      .map((tc) => `<option value="${tc.id}" ${item.task_class_id === tc.id ? "selected" : ""}>${esc(tc.name)}</option>`)
      .join("");
    const wfOpts = `<option value="">None</option>` + d.workflows
      .map((w) => `<option value="${w.id}" ${item.workflow_id === w.id ? "selected" : ""}>${esc(w.name)}</option>`)
      .join("");

    const tagChips = d.tags
      .map((t) => {
        const selected = itemTagIds.has(t.id);
        return `<button type="button" class="tag-pill tag-toggle ${selected ? "is-selected" : ""}" data-facet="${esc(t.facet)}" data-tag-id="${t.id}">${esc(t.facet)}:${esc(t.name)}</button>`;
      })
      .join("");

    return `
      <div class="triage-panel" data-triage-for="${item.id}">
        <div class="triage-grid">
          <div class="field">
            <label>Type</label>
            <select class="input-compact" data-field="item_type">
              <option value="note" ${item.item_type === "note" ? "selected" : ""}>Note</option>
              <option value="task" ${item.item_type === "task" ? "selected" : ""}>Task</option>
              <option value="event" ${item.item_type === "event" ? "selected" : ""}>Event</option>
            </select>
          </div>
          <div class="field">
            <label>Task Class (LIM)</label>
            <select class="input-compact" data-field="task_class_id">${tcOpts}</select>
          </div>
          <div class="field">
            <label>Workflow (TIM)</label>
            <select class="input-compact" data-field="workflow_id">${wfOpts}</select>
          </div>
          <div class="field">
            <label>Est. Minutes</label>
            <input type="number" min="1" class="input-compact" data-field="est_duration_min" value="${esc(item.est_duration_min ?? "")}" placeholder="e.g. 20">
          </div>
          <div class="field">
            <label>Priority (1=High)</label>
            <select class="input-compact" data-field="priority">
              ${[1, 2, 3, 4, 5].map((p) => `<option value="${p}" ${Number(item.priority) === p ? "selected" : ""}>!${p}</option>`).join("")}
            </select>
          </div>
          <div class="field">
            <label>Min Energy</label>
            <select class="input-compact" data-field="min_energy">
              <option value="">Any</option>
              ${[1, 2, 3, 4, 5].map((e) => `<option value="${e}" ${Number(item.min_energy) === e ? "selected" : ""}>${e}</option>`).join("")}
            </select>
          </div>
        </div>
        <div class="field" style="margin-top:0.55rem">
          <label>Tags (click to toggle)</label>
          <div class="chip-row">${tagChips || `<span class="muted small">Create tags in the sidebar first.</span>`}</div>
        </div>
        <div class="item-card__actions">
          <button type="button" class="btn btn--primary btn--sm" data-save-triage="${item.id}" data-target-status="active">Save & Activate</button>
          <button type="button" class="btn btn--secondary btn--sm" data-save-triage="${item.id}" data-target-status="${esc(item.status)}">Save</button>
          <button type="button" class="btn btn--ghost btn--sm" data-set-status="${item.id}" data-status="completed">Mark Done</button>
          <button type="button" class="btn btn--ghost btn--sm" data-set-status="${item.id}" data-status="deferred">Defer</button>
          <button type="button" class="btn btn--danger-ghost btn--sm" data-delete-item="${item.id}">Delete</button>
        </div>
      </div>
    `;
  }

  function renderInbox() {
    const items = state.data?.inbox_items || [];
    const container = $("#inbox-list");
    if (!items.length) {
      container.innerHTML = `<div class="empty-state">Inbox clear! Capture a thought above, or head to <strong>Act Now</strong>.</div>`;
      return;
    }

    container.innerHTML = items
      .map((item) => `
        <article class="item-card">
          <div class="item-card__head">
            <h3 class="item-card__title">${esc(item.title || "Untitled capture")}</h3>
            <span class="badge badge--${esc(item.item_type)}">${esc(item.item_type)}</span>
          </div>
          <p class="item-card__content">${esc(item.content)}</p>
          <div class="item-card__meta">
            ${item.est_duration_min ? `<span class="badge">${item.est_duration_min}m</span>` : ""}
            ${item.workflow_name ? `<span class="badge">${esc(item.workflow_name)}</span>` : ""}
            ${renderTagPills(item.tags)}
          </div>
          ${renderTriageForm(item)}
        </article>
      `)
      .join("");
  }

  function renderNowList(latestState, eligible, blocked) {
    const summary = $("#now-state-summary");
    if (latestState) {
      const parts = [];
      if (latestState.mood) parts.push(`Mood: ${latestState.mood}`);
      if (latestState.energy_level) parts.push(`Energy: ${latestState.energy_level}/5`);
      if (latestState.available_minutes) parts.push(`Time: ${latestState.available_minutes}m`);
      if (latestState.current_location_role_name) parts.push(`Role: ${latestState.current_location_role_name}`);
      if (latestState.active_corridor_name) parts.push(`Corridor: ${latestState.active_corridor_name}`);
      summary.textContent = parts.join(" · ") || "Eligible tasks ranked by current state.";
    }

    const list = $("#now-list");
    if (!eligible || !eligible.length) {
      list.innerHTML = `<div class="empty-state">No eligible tasks match your current Context Stack.</div>`;
    } else {
      list.innerHTML = eligible
        .map((item) => {
          const places = (item.place_matches || [])
            .slice(0, 3)
            .map((pm) => `<span class="badge ${pm.place_scope === "private_user_place" ? "badge--place-private" : "badge--place-public"}">${esc(pm.place_label)} (${esc(pm.location_role_code)})</span>`)
            .join("");
          const reasons = (item.fit_reasons || [])
            .map((r) => `<span class="badge badge--reason">${esc(r)}</span>`)
            .join("");
          return `
            <article class="item-card">
              <div class="item-card__head">
                <h3 class="item-card__title">${esc(item.title || item.content.slice(0, 60))}</h3>
                <span class="badge">!${item.priority}${item.est_duration_min ? ` · ${item.est_duration_min}m` : ""}</span>
              </div>
              <p class="item-card__content">${esc(item.content)}</p>
              <div class="item-card__meta">${reasons}</div>
              <div class="item-card__meta">${places}${renderTagPills(item.tags)}</div>
              <div class="item-card__actions">
                <button type="button" class="btn btn--primary btn--sm" data-set-status="${item.id}" data-status="completed">Complete</button>
                <button type="button" class="btn btn--ghost btn--sm" data-set-status="${item.id}" data-status="inbox">Move to Reflect</button>
              </div>
            </article>
          `;
        })
        .join("");
    }

    $("#blocked-count").textContent = (blocked || []).length;
    $("#blocked-list").innerHTML = (blocked || [])
      .map((b) => `
        <article class="item-card">
          <div class="item-card__head">
            <h3 class="item-card__title">${esc(b.title)}</h3>
            <span class="badge">Blocked</span>
          </div>
          <p class="muted small" style="margin:0.35rem 0 0">Waiting on: <strong>${esc(b.blocked_by)}</strong></p>
        </article>
      `)
      .join("");
  }

  function renderLibraryList(items) {
    const container = $("#library-list");
    if (!items || !items.length) {
      container.innerHTML = `<div class="empty-state">No items match the current search and Context Stack.</div>`;
      return;
    }

    container.innerHTML = items
      .map((item) => `
        <article class="item-card">
          <div class="item-card__head">
            <h3 class="item-card__title">${esc(item.title || "Untitled")}</h3>
            <div class="chip-row">
              <span class="badge badge--${esc(item.item_type)}">${esc(item.item_type)}</span>
              <span class="badge badge--${esc(item.status)}">${esc(item.status)}</span>
            </div>
          </div>
          <p class="item-card__content">${esc(item.content)}</p>
          <div class="item-card__meta">
            ${item.est_duration_min ? `<span class="badge">${item.est_duration_min}m</span>` : ""}
            ${item.workflow_name ? `<span class="badge">${esc(item.workflow_name)}</span>` : ""}
            ${item.task_class_name ? `<span class="badge">${esc(item.task_class_name)}</span>` : ""}
            ${renderTagPills(item.tags)}
          </div>
          <div class="item-card__actions">
            <button type="button" class="btn btn--ghost btn--sm" data-toggle-edit="${item.id}">${state.editingId === item.id ? "Close" : "Reflect / Edit"}</button>
            ${item.status !== "completed"
              ? `<button type="button" class="btn btn--secondary btn--sm" data-set-status="${item.id}" data-status="completed">Mark Done</button>`
              : `<button type="button" class="btn btn--ghost btn--sm" data-set-status="${item.id}" data-status="active">Reopen</button>`}
          </div>
          ${state.editingId === item.id ? renderTriageForm(item) : ""}
        </article>
      `)
      .join("");
  }

  function renderPlans() {
    const d = state.data;
    if (!d) return;

    $("#plans-grid").innerHTML = (d.plans || [])
      .map((p) => {
        const pct = Math.round((p.completion_rate || 0) * 100);
        const targetPct = Math.round((p.target_completion_rate || 0.75) * 100);
        const health = p.health_status || "on_track";
        return `
          <article class="item-card">
            <div class="item-card__head">
              <h3 class="item-card__title">${esc(p.name)}</h3>
              <span class="badge badge--${esc(health)}">${esc(health.replace("_", " "))}</span>
            </div>
            <p class="muted small" style="margin:0.35rem 0">${esc(p.description || "")}</p>
            <div class="progress-bar"><div class="progress-bar__fill" style="width:${pct}%"></div></div>
            <p class="muted small" style="margin:0">${p.completed_items || 0} / ${p.total_items || 0} items done (${pct}% vs ${targetPct}% target)</p>
          </article>
        `;
      })
      .join("");

    $("#templates-list").innerHTML = (d.workflow_templates || [])
      .map((tpl) => `
        <article class="item-card">
          <div class="item-card__head">
            <div>
              <h3 class="item-card__title">${esc(tpl.name)}</h3>
              <p class="muted small" style="margin:0.2rem 0 0">${esc(tpl.description || "")}</p>
            </div>
            <button type="button" class="btn btn--primary btn--sm" data-instantiate-tpl="${tpl.id}">Instantiate This Week</button>
          </div>
          <div class="item-card__meta" style="margin-top:0.5rem">
            ${(tpl.steps || []).map((s) => `<span class="badge">${esc(s.title)}${s.est_duration_min ? ` (${s.est_duration_min}m)` : ""}</span>`).join(" → ")}
          </div>
        </article>
      `)
      .join("");

    $("#workflows-list").innerHTML = (d.workflows || [])
      .map((w) => `
        <article class="item-card">
          <div class="item-card__head">
            <h3 class="item-card__title">${esc(w.name)}</h3>
            <span class="badge">${w.completed_count || 0} / ${w.item_count || 0} done</span>
          </div>
          <p class="muted small" style="margin:0.25rem 0 0">${esc(w.plan_name || "Unassigned plan")} · ${esc(w.start_date || "")} to ${esc(w.end_date || "")}</p>
        </article>
      `)
      .join("");

    const sigs = (d.corridors || []).map((c) => `
      <article class="item-card">
        <div class="item-card__head">
          <h3 class="item-card__title">${esc(c.name)}</h3>
          <span class="badge">${esc(c.travel_mode)} · ~${c.est_travel_min || "?"}m</span>
        </div>
        <p class="muted small" style="margin:0.25rem 0 0">Coarse 300m cells: ${esc(c.grid_cells_json || "[]")}</p>
      </article>
    `).join("") + (d.mobility_signals || []).map((m) => `
      <article class="item-card">
        <div class="item-card__head">
          <h3 class="item-card__title">${esc(m.signal_type)} (${esc(m.source_system)})</h3>
          <span class="badge badge--place-public">${esc(m.grid_cell_id || "")}</span>
        </div>
        <p class="muted small" style="margin:0.25rem 0 0"><code>${esc(m.payload_json)}</code></p>
      </article>
    `).join("");
    $("#signals-list").innerHTML = sigs || `<div class="empty-state">No cached corridors or mobility signals yet.</div>`;
  }

  function switchTab(tab) {
    state.activeTab = tab;
    $$(".tab").forEach((b) => b.classList.toggle("is-active", b.dataset.tab === tab));
    $$(".tab-panel").forEach((p) => {
      const active = p.id === `panel-${tab}`;
      p.classList.toggle("is-active", active);
      p.hidden = !active;
    });
  }

  // Event wiring
  document.addEventListener("DOMContentLoaded", () => {
    $("#capture-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = $("#capture-input");
      const text = input.value.trim();
      if (!text) return;
      try {
        const res = await api("/api/capture", { method: "POST", body: JSON.stringify({ text }) });
        input.value = "";
        const found = res.parsed.tokens_found.length
          ? ` (parsed: ${res.parsed.tokens_found.join(", ")})`
          : "";
        showToast(`Captured ${res.item.item_type} into Reflect inbox${found}`);
        await loadBootstrap();
      } catch (err) {
        showToast(`Error: ${err.message}`);
      }
    });

    $$(".hint-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        $("#capture-input").value = btn.dataset.sample;
        $("#capture-input").focus();
      });
    });

    $$(".mood-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.sim.mood = btn.dataset.mood;
        renderSimBar();
        document.body.dataset.mood = state.sim.mood;
      });
    });
    $$(".time-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.sim.minutes = Number(btn.dataset.min);
        renderSimBar();
      });
    });
    $("#sim-energy").addEventListener("change", (e) => { state.sim.energy = Number(e.target.value); });
    $("#sim-role").addEventListener("change", (e) => { state.sim.role = e.target.value; });

    $("#btn-save-state").addEventListener("click", async () => {
      try {
        await api("/api/state", {
          method: "POST",
          body: JSON.stringify({
            mood: state.sim.mood,
            energy_level: state.sim.energy,
            available_minutes: state.sim.minutes,
            location_role_code: state.sim.role || null,
          }),
        });
        showToast(`State updated: ${state.sim.mood}, energy ${state.sim.energy}/5, ${state.sim.minutes}m`);
        await loadBootstrap();
        switchTab("now");
      } catch (err) {
        showToast(`Error: ${err.message}`);
      }
    });

    $$(".tab").forEach((btn) => btn.addEventListener("click", () => switchTab(btn.dataset.tab)));

    $("#btn-toggle-tag-form").addEventListener("click", () => {
      const f = $("#tag-form");
      f.hidden = !f.hidden;
    });

    $("#tag-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api("/api/tags", {
          method: "POST",
          body: JSON.stringify({
            name: $("#new-tag-name").value.trim(),
            facet: $("#new-tag-facet").value,
            parent_id: $("#new-tag-parent").value || null,
          }),
        });
        $("#new-tag-name").value = "";
        $("#tag-form").hidden = true;
        showToast("Tag added to Tag Tree");
        await loadBootstrap();
      } catch (err) {
        showToast(`Error: ${err.message}`);
      }
    });

    $("#btn-clear-stack").addEventListener("click", async () => {
      state.contextTags = [];
      renderContextStack();
      renderTagTree();
      await refreshLibraryAndNow();
    });

    let searchTimer = null;
    $("#search-input").addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(async () => {
        await refreshLibraryAndNow();
        if (state.searchQuery.trim() && state.activeTab !== "library") switchTab("library");
      }, 200);
    });

    $$("#type-filter-chips .filter-chip").forEach((btn) => {
      btn.addEventListener("click", async () => {
        state.typeFilter = btn.dataset.type;
        $$("#type-filter-chips .filter-chip").forEach((b) => b.classList.toggle("is-active", b === btn));
        await refreshLibraryAndNow();
      });
    });

    const resetBtn = $("#btn-reset-demo");
    if (resetBtn) {
      resetBtn.addEventListener("click", async () => {
        if (!confirm("Reset the Cloud Run preview database back to the default demo dataset?")) return;
        await api("/api/demo/reset", { method: "POST" });
        state.contextTags = [];
        state.searchQuery = "";
        $("#search-input").value = "";
        showToast("Demo dataset restored.");
        await loadBootstrap();
      });
    }

    // Delegated click handler for dynamic cards and Tag Tree
    document.body.addEventListener("click", async (e) => {
      const pushBtn = e.target.closest("[data-push-tag]");
      if (pushBtn) {
        const k = pushBtn.dataset.pushTag;
        const idx = state.contextTags.indexOf(k);
        if (idx >= 0) state.contextTags.splice(idx, 1);
        else state.contextTags.push(k);
        renderContextStack();
        renderTagTree();
        await refreshLibraryAndNow();
        return;
      }

      const popBtn = e.target.closest("[data-pop-tag]");
      if (popBtn) {
        state.contextTags = state.contextTags.filter((x) => x !== popBtn.dataset.popTag);
        renderContextStack();
        renderTagTree();
        await refreshLibraryAndNow();
        return;
      }

      const toggleTag = e.target.closest(".tag-toggle");
      if (toggleTag) {
        toggleTag.classList.toggle("is-selected");
        return;
      }

      const editBtn = e.target.closest("[data-toggle-edit]");
      if (editBtn) {
        const id = Number(editBtn.dataset.toggleEdit);
        state.editingId = state.editingId === id ? null : id;
        await refreshLibraryAndNow();
        return;
      }

      const saveBtn = e.target.closest("[data-save-triage]");
      if (saveBtn) {
        const id = Number(saveBtn.dataset.saveTriage);
        const panel = saveBtn.closest("[data-triage-for]");
        const payload = { status: saveBtn.dataset.targetStatus };
        panel.querySelectorAll("[data-field]").forEach((el) => {
          payload[el.dataset.field] = el.value === "" ? null : el.value;
        });
        payload.tag_ids = Array.from(panel.querySelectorAll(".tag-toggle.is-selected")).map((el) => Number(el.dataset.tagId));
        try {
          await api(`/api/items/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
          state.editingId = null;
          showToast(payload.status === "active" ? "Updated & activated!" : "Saved changes.");
          await loadBootstrap();
        } catch (err) {
          showToast(`Error: ${err.message}`);
        }
        return;
      }

      const statusBtn = e.target.closest("[data-set-status]");
      if (statusBtn) {
        const id = Number(statusBtn.dataset.setStatus);
        const nextStatus = statusBtn.dataset.status;
        try {
          await api(`/api/items/${id}`, { method: "PATCH", body: JSON.stringify({ status: nextStatus }) });
          showToast(`Marked as ${nextStatus}.`);
          await loadBootstrap();
        } catch (err) {
          showToast(`Error: ${err.message}`);
        }
        return;
      }

      const delBtn = e.target.closest("[data-delete-item]");
      if (delBtn) {
        const id = Number(delBtn.dataset.deleteItem);
        if (!confirm("Delete this item?")) return;
        await api(`/api/items/${id}`, { method: "DELETE" });
        showToast("Item deleted.");
        await loadBootstrap();
        return;
      }

      const tplBtn = e.target.closest("[data-instantiate-tpl]");
      if (tplBtn) {
        const tplId = Number(tplBtn.dataset.instantiateTpl);
        const planId = state.data?.plans?.[0]?.id || null;
        try {
          const res = await api("/api/workflows/instantiate", {
            method: "POST",
            body: JSON.stringify({ template_id: tplId, plan_id: planId }),
          });
          showToast(`Created workflow "${res.workflow.name}" (${res.created_item_ids.length} items)`);
          await loadBootstrap();
        } catch (err) {
          showToast(`Error: ${err.message}`);
        }
      }
    });

    loadBootstrap().catch((err) => showToast(`Failed to load: ${err.message}`));
  });
})();
