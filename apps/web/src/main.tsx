import { ready } from "@vibeflow/contracts";
import { invoke, isTauri } from "@tauri-apps/api/core";
import { Shell } from "@vibeflow/ui";
import { createRoot } from "react-dom/client";
import "./style.css";

const root = document.getElementById("root");
const control = isTauri() ? (operation:string)=>invoke<string>("security",{operation}) : undefined;
if (root) createRoot(root).render(<Shell probe={ready} control={control} />);
