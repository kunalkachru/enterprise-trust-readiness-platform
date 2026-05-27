import "../styles.css";

import { loadDashboardPage } from "./dashboard-page.ts";
import { readDashboardRuntime } from "../lib/runtime.ts";

const root = document.querySelector("#app");

if (!(root instanceof HTMLElement)) {
  throw new Error("Dashboard root element not found");
}

void loadDashboardPage(root, readDashboardRuntime(window));
