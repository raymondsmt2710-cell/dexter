import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider, createBrowserRouter } from "react-router-dom";

import App from "./App";
import Layout from "./pages/Layout";
import Home from "./pages/Home";
import Guide from "./pages/Guide";
import GuideDetail from "./pages/GuideDetail";
import Standards from "./pages/Standards";
import ProjectForm from "./pages/ProjectForm";
import ProjectDetail from "./pages/ProjectDetail";
import Estimate from "./pages/Estimate";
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
        <Guide />
      </Layout>
    ),
  },
  {
    path: "/panduan/:slug",
    element: (
      <Layout>
        <GuideDetail />
      </Layout>
    ),
  },
  {
    path: "/standar",
    element: (
      <Layout>
        <Standards />
      </Layout>
    ),
  },
  {
    path: "/proyek",
    element: (
      <Layout>
        <ProjectForm />
      </Layout>
    ),
  },
  {
    path: "/proyek/:id",
    element: (
      <Layout>
        <ProjectDetail />
      </Layout>
    ),
  },
  {
    path: "/estimasi",
    element: (
      <Layout>
        <Estimate />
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
