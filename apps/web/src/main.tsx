import { ready } from "@vibeflow/contracts";
import { Shell } from "@vibeflow/ui";
import { createRoot } from "react-dom/client";
import "./style.css";

const root = document.getElementById("root");
if (root) createRoot(root).render(<Shell probe={ready} />);
