import "@fontsource-variable/geist";
import "@fontsource-variable/newsreader";
import "./styles/tokens.css";
import "./styles/base.css";
import "./styles/forms.css";
import "./styles/chat.css";

import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";

createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <AuthProvider>
      <App />
    </AuthProvider>
  </BrowserRouter>
);
