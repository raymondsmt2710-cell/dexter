import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider, createBrowserRouter } from "react-router-dom";

import App from "./App";
import Layout from "./pages/Layout";
import Home from "./pages/Home";
import "./styles.css";

const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <Layout>
        <Home />
      </Layout>
    ),
  },
  {
    path: "/panduan",
    element: (
      <Layout>
        <p>Panduan struktur (segera).</p>
      </Layout>
    ),
  },
  {
    path: "/analisis",
    element: <App />,
  },
  {
    path: "*",
    element: (
      <Layout>
        <p>Halaman tidak ditemukan.</p>
      </Layout>
    ),
  },
]);

const root = document.getElementById("root");

if (!root) {
  throw new Error("Elemen #root tidak ditemukan.");
}

createRoot(root).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
);
