import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import App from "./App.jsx";
import { FavoritesProvider } from "./context/FavoritesContext.jsx";
import { NotificationProvider } from "./context/NotificationContext.jsx";
import { SystemStatusProvider } from "./context/SystemStatusContext.jsx";

import "./index.css";
import "./styles/variables.css";
import "./styles/animations.css";
import "./styles/ui.css";
import "./styles/Toast.css";
import "./styles/ActivityFeed.css";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <SystemStatusProvider>
      <NotificationProvider>
        <FavoritesProvider>
          <App />
        </FavoritesProvider>
      </NotificationProvider>
    </SystemStatusProvider>
  </StrictMode>,
);