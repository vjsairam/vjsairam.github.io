"use strict";

const estimate = document.getElementById("estimate");
const clusters = document.getElementById("clusters");
const days = document.getElementById("days");
const dollars = new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD", minimumFractionDigits: 0, maximumFractionDigits: 2
});

// AWS version support list prices per cluster hour, in cents, 20 December 2026.
const standard = 10;
const extended = 60;

function update() {
  const valid = clusters.validity.valid && days.validity.valid;
  for (const field of [clusters, days]) {
    field.setAttribute("aria-invalid", String(!field.validity.valid));
  }
  document.getElementById("error").hidden = valid;
  document.getElementById("totals").hidden = !valid;
  if (!valid) return;

  const hours = clusters.valueAsNumber * days.valueAsNumber * 24;
  document.getElementById("hours").textContent = hours.toLocaleString("en-US");
  document.getElementById("standard").textContent = dollars.format(hours * standard / 100);
  document.getElementById("extended").textContent = dollars.format(hours * extended / 100);
  document.getElementById("extra").textContent = dollars.format(hours * (extended - standard) / 100);
}

estimate.addEventListener("input", update);
window.addEventListener("pageshow", update);
update();
estimate.hidden = false;
