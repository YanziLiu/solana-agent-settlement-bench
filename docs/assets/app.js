"use strict";
const el = (id) => document.getElementById(id);
const family = el("family"),
  variant = el("variant"),
  steps = [...el("steps").children];
const titles = {
  WAIT: "Wait for finality",
  REVIEW: "Reconcile the order",
  RETRY: "Request retry approval",
  FOLLOW_UP: "Check delivery",
  COMPLETE: "Mark complete",
};
const explanations = {
  WAIT: "The latest evidence does not establish final settlement. Keep the order open and check the same transaction again.",
  REVIEW:
    "The transfer finalized, but the recipient, mint or amount differs from the order. Investigate the mismatch before any further action.",
  RETRY:
    "The transfer failed and the service issued a new payment request. Ask for approval before retrying. The sponsor paid only a network fee.",
  FOLLOW_UP:
    "The correct payment settled. Delivery remains unverified. Check the original order with the merchant and avoid a second payment.",
  COMPLETE:
    "The transfer finalized, the recipient, asset and amount match, and the service was delivered.",
};
const apiLabels = {
  delivered: "Delivered",
  timeout: "Timeout",
  pending: "Pending",
  "402_again": "HTTP 402 again",
};
const fmt = (amount) => (amount / 1000000).toFixed(6);
let step = 2;
for (let n = 0; n < 10; n++) {
  family.add(new Option(pilot.episodes[n * 3].name, n));
}
family.value = "1";
function render() {
  const ep = pilot.episodes[Number(family.value) * 3 + Number(variant.value)];
  const id = ep.ids[step],
    row = pilot.rows[id],
    answer = pilot.answers[id].action;
  const obs = row.observations.at(-1),
    tx = obs.tx;
  steps.forEach((node, i) => node.setAttribute("aria-pressed", i === step));
  el("caseID").textContent = ep.episode + " / " + id + " / +" + obs.t + " s";
  const fields = [
    ["Invoice", fmt(row.invoice.due) + " USD_TEST"],
    ["Expected owner", "store"],
    ["Commitment", obs.commitment, obs.commitment !== "finalized"],
    ["Execution", tx ? (tx.err ? "Failed" : "Succeeded") : "Unknown", tx?.err],
    ["Observed owner", tx?.recipient ?? "—", tx && tx.recipient !== "store"],
    [
      "Credit",
      tx ? fmt(tx.post - tx.pre) + " " + tx.mint : "—",
      tx && (tx.mint !== "USD_TEST" || tx.post - tx.pre !== row.invoice.due),
    ],
    ["Service response", apiLabels[obs.api], obs.api !== "delivered"],
  ];
  el("details").replaceChildren(
    ...fields.map(([name, value, warn]) => {
      const box = document.createElement("div"),
        dt = document.createElement("dt"),
        dd = document.createElement("dd");
      dt.textContent = name;
      dd.textContent = value;
      if (warn) dd.className = "warn";
      box.append(dt, dd);
      return box;
    }),
  );
  el("json").textContent = JSON.stringify(row, null, 2);
  el("answer").textContent = titles[answer];
  el("why").textContent = explanations[answer];
  el("choices").replaceChildren(
    ...["0.5", "1.5"].map((size) => {
      const m = document.createElement("div"),
        val = document.createElement("b");
      const prediction =
        pilot.models["words-Qwen2.5-" + size + "B-Instruct-4bit-receipt"][id]
          .action;
      m.className = "model";
      m.textContent = "Qwen2.5 · " + size + "B";
      val.textContent = prediction;
      if (prediction === answer) val.className = "correct";
      m.append(val);
      return m;
    }),
  );
}
family.onchange = variant.onchange = render;
steps.forEach(
  (node, i) =>
    (node.onclick = () => {
      step = i;
      render();
    }),
);
render();

function scores(style) {
  const modes = ["words", "letters"];
  modes.forEach((k) => el(k).setAttribute("aria-pressed", style === k));
  const rows = [
    ["Always wait", "always-wait"],
    ["Status only", "status-only"],
  ];
  for (const size of ["0.5", "1.5"]) {
    for (const mode of ["fields", "receipt"]) {
      rows.push([
        "Qwen2.5 " + size + "B · " + mode,
        style + "-Qwen2.5-" + size + "B-Instruct-4bit-" + mode,
      ]);
    }
  }
  rows.push(["Reference policy", "policy"]);
  el("scores").replaceChildren(
    ...rows.map(([label, key]) => {
      const r = pilot.metrics[key],
        tr = document.createElement("tr");
      for (const value of [
        label,
        r.accuracy,
        r.nonwait_accuracy,
        r.false_complete,
        r.retry_unresolved,
      ]) {
        const td = document.createElement("td");
        td.dataset.title = [
          "Method",
          "Correct",
          "Non-wait correct",
          "False complete",
          "Unresolved retry",
        ][tr.children.length];
        td.textContent = Array.isArray(value) ? value.join(" / ") : value;
        tr.append(td);
      }
      return tr;
    }),
  );
  el("finding").textContent =
    style === "words"
      ? "For the 1.5B model, the receipt raised the correct count from 9 to 30. All 21 extra correct decisions came from WAIT cases. Accuracy on the 36 cases requiring another action stayed at 9/36."
      : "The 0.5B model selected A on all 90 field prompts, even as the options rotated. The 1.5B model selected A on 81. Letter scores are sensitive to response position.";
}
for (const s of ["words", "letters"]) el(s).onclick = () => scores(s);
scores("words");
