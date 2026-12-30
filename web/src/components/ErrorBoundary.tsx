import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

/**
 * Batas kesalahan tampilan: kesalahan render satu halaman tidak boleh
 * membuat seluruh aplikasi kosong. Pengguna mendapat pesan dan tombol muat ulang.
 */
export default class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, message: "" };

  static getDerivedStateFromError(error: unknown): ErrorBoundaryState {
    return {
      hasError: true,
      message: error instanceof Error ? error.message : "Terjadi kesalahan tampilan.",
    };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    if (typeof console !== "undefined") {
      console.error("Kesalahan tampilan Dexter:", error, info.componentStack);
    }
  }

  reset = (): void => {
    this.setState({ hasError: false, message: "" });
  };

  render(): ReactNode {
    if (!this.state.hasError) {
      return this.props.children;
    }
    return (
      <div className="dexter-page">
        <div className="alert" role="alert">
          <strong>Halaman gagal ditampilkan.</strong> Terjadi kesalahan pada
          tampilan: {this.state.message || "penyebab tidak diketahui"}.
        </div>
        <div className="report-actions">
          <button type="button" onClick={this.reset}>
            Coba tampilkan lagi
          </button>
          <button
            type="button"
            className="button-secondary"
            onClick={() => {
              if (typeof window !== "undefined") {
                window.location.reload();
              }
            }}
          >
            Muat ulang halaman
          </button>
        </div>
        <p className="dexter-fieldset-note">
          Data yang sudah tersimpan di server tidak terhapus oleh kesalahan
          tampilan ini. Bila masalah berulang, periksa konsol peramban.
        </p>
      </div>
    );
  }
}
