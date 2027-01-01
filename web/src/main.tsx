import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider, createBrowserRouter } from "react-router-dom";

import App from "./App";
import { AuthProvider } from "./auth";
import Layout from "./pages/Layout";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Guide from "./pages/Guide";
import GuideDetail from "./pages/GuideDetail";
import Standards from "./pages/Standards";
import ProjectForm from "./pages/ProjectForm";
import ProjectDetail from "./pages/ProjectDetail";
import Kawasan from "./pages/Kawasan";
import KawasanDetail from "./pages/KawasanDetail";
import Calculator from "./pages/Calculator";
import Rab from "./pages/Rab";
import Report from "./pages/Report";
import Estimate from "./pages/Estimate";
import Tanah from "./pages/Tanah";
import Material from "./pages/Material";
import Gaya from "./pages/Gaya";
import GayaDetail from "./pages/GayaDetail";
import Rekomendasi from "./pages/Rekomendasi";
import StudiKasus from "./pages/StudiKasus";
import StudiKasusDetail from "./pages/StudiKasusDetail";
import Consult from "./pages/Consult";
import About from "./pages/About";
import Alur from "./pages/Alur";
import Glosarium from "./pages/Glosarium";
import Preferensi from "./pages/Preferensi";
import SharePage from "./pages/SharePage";
import NotFound from "./pages/NotFound";
import { PreferencesProvider } from "./preferences";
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
    path: "/masuk",
    element: (
      <Layout>
        <Login />
      </Layout>
    ),
  },
  {
    path: "/daftar",
    element: (
      <Layout>
        <Register />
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
    path: "/kawasan",
    element: (
      <Layout>
        <Kawasan />
      </Layout>
    ),
  },
  {
    path: "/kawasan/:id",
    element: (
      <Layout>
        <KawasanDetail />
      </Layout>
    ),
  },
  {
    path: "/kalkulator",
    element: (
      <Layout>
        <Calculator />
      </Layout>
    ),
  },
  {
    path: "/rab",
    element: (
      <Layout>
        <Rab />
      </Layout>
    ),
  },
  {
    path: "/laporan",
    element: (
      <Layout>
        <Report />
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
    path: "/tanah",
    element: (
      <Layout>
        <Tanah />
      </Layout>
    ),
  },
  {
    path: "/material",
    element: (
      <Layout>
        <Material />
      </Layout>
    ),
  },
  {
    path: "/gaya",
    element: (
      <Layout>
        <Gaya />
      </Layout>
    ),
  },
  {
    path: "/gaya/:slug",
    element: (
      <Layout>
        <GayaDetail />
      </Layout>
    ),
  },
  {
    path: "/rekomendasi",
    element: (
      <Layout>
        <Rekomendasi />
      </Layout>
    ),
  },
  {
    path: "/studi-kasus",
    element: (
      <Layout>
        <StudiKasus />
      </Layout>
    ),
  },
  {
    path: "/studi-kasus/:id",
    element: (
      <Layout>
        <StudiKasusDetail />
      </Layout>
    ),
  },
  {
    path: "/analisis",
    element: (
      <Layout>
        <App />
      </Layout>
    ),
  },
  {
    path: "/konsultasi",
    element: (
      <Layout>
        <Consult />
      </Layout>
    ),
  },
  {
    path: "/tentang",
    element: (
      <Layout>
        <About />
      </Layout>
    ),
  },
  {
    path: "/alur",
    element: (
      <Layout>
        <Alur />
      </Layout>
    ),
  },
  {
    path: "/glosarium",
    element: (
      <Layout>
        <Glosarium />
      </Layout>
    ),
  },
  {
    path: "/preferensi",
    element: (
      <Layout>
        <Preferensi />
      </Layout>
    ),
  },
  {
    path: "/bagikan/:token",
    element: (
      <Layout>
        <SharePage />
      </Layout>
    ),
  },
  {
    path: "*",
    element: (
      <Layout>
        <NotFound />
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
    <PreferencesProvider>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </PreferencesProvider>
  </StrictMode>,
);
