"""Unit test untuk alat audit lisensi dan pemeriksaan lingkungan.

Tes ini penting karena audit lisensi adalah pengaman hukum proyek:
salah klasifikasi bisa membuat produk komersial melanggar lisensi.
"""

from __future__ import annotations

from structcollapse.tools.doctor import (
    CheckResult,
    Status,
    check_python_version,
    format_report,
    run_all_checks,
)
from structcollapse.tools.licenses import (
    PackageLicense,
    Risk,
    classify_license,
    collect_licenses,
    render_markdown,
)


class TestClassifyLicense:
    def test_mit_safe(self) -> None:
        assert classify_license("MIT License") is Risk.SAFE

    def test_bsd_safe(self) -> None:
        assert classify_license("BSD-3-Clause") is Risk.SAFE

    def test_apache_safe(self) -> None:
        assert classify_license("Apache Software License") is Risk.SAFE

    def test_psf_safe(self) -> None:
        assert classify_license("PSF-2.0") is Risk.SAFE

    def test_gpl_risky(self) -> None:
        assert classify_license("GNU General Public License v3 (GPLv3)") is Risk.RISKY

    def test_agpl_risky(self) -> None:
        assert classify_license("GNU Affero General Public License v3") is Risk.RISKY

    def test_lgpl_caution(self) -> None:
        assert classify_license("GNU Lesser General Public License v3 (LGPLv3)") is Risk.CAUTION

    def test_mpl_caution(self) -> None:
        assert classify_license("Mozilla Public License 2.0 (MPL 2.0)") is Risk.CAUTION

    def test_uc_regents_restricted(self) -> None:
        """Kasus paling penting: lisensi OpenSees bukan OSI, harus RESTRICTED."""
        assert (
            classify_license("Copyright @ The Regents of the University of California")
            is Risk.RESTRICTED
        )

    def test_kosong_unknown(self) -> None:
        assert classify_license("") is Risk.UNKNOWN

    def test_tidak_dikenal_unknown_bukan_safe(self) -> None:
        """Kegagalan harus condong ke hati-hati, bukan ke 'aman'."""
        assert classify_license("LICENSE.md") is Risk.UNKNOWN


class TestCollectLicenses:
    def test_paket_berisiko_diurutkan_dahulu(self) -> None:
        records = [
            {"Name": "numpy", "Version": "2.0", "License": "BSD-3-Clause"},
            {"Name": "badpkg", "Version": "1.0", "License": "GPL-3.0"},
            {"Name": "midpkg", "Version": "1.0", "License": "LGPL-3.0"},
        ]
        packages = collect_licenses(records)
        assert packages[0].name == "badpkg"
        assert packages[0].risk is Risk.RISKY
        assert packages[-1].risk is Risk.SAFE

    def test_openseespy_diberi_catatan_khusus(self) -> None:
        """Metadata OpenSeesPy melaporkan 'LICENSE.md' (tidak terdeteksi),
        jadi harus ditangani lewat basis pengetahuan eksplisit."""
        records = [{"Name": "openseespy", "Version": "3.8.0", "License": "LICENSE.md"}]
        package = collect_licenses(records)[0]
        assert package.risk is Risk.RESTRICTED
        assert "UC Berkeley" in package.note or "California" in package.note
        assert package.risk is not Risk.SAFE

    def test_to_dict(self) -> None:
        package = PackageLicense("x", "1.0", "MIT", Risk.SAFE)
        assert package.to_dict()["risk"] == "SAFE"


class TestRenderMarkdown:
    def test_memuat_peringatan_untuk_paket_berisiko(self) -> None:
        packages = collect_licenses(
            [
                {"Name": "openseespy", "Version": "3.8", "License": "LICENSE.md"},
                {"Name": "numpy", "Version": "2.0", "License": "BSD-3-Clause"},
            ]
        )
        text = render_markdown(packages)
        assert "PERHATIAN" in text
        assert "openseespy" in text
        assert "RISK" in text or "RISK" in text.upper()

    def test_tanpa_paket_berisiko(self) -> None:
        packages = collect_licenses([{"Name": "numpy", "Version": "2.0", "License": "MIT"}])
        text = render_markdown(packages)
        assert "Tidak ada paket berisiko" in text


class TestDoctor:
    def test_versi_python_saat_ini_ok(self) -> None:
        """Tes berjalan, jadi versi Python pastinya didukung."""
        result = check_python_version()
        assert result.status is Status.OK

    def test_semua_pemeriksaan_berjalan(self) -> None:
        results = run_all_checks()
        assert len(results) >= 5
        assert all(isinstance(r, CheckResult) for r in results)

    def test_tidak_ada_yang_gagal_di_lingkungan_dev(self) -> None:
        """Lingkungan pengembangan harus bersih dari kegagalan."""
        failures = [r for r in run_all_checks() if r.status is Status.FAIL]
        assert not failures, [f"{r.name}: {r.detail}" for r in failures]

    def test_laporan_memuat_status(self) -> None:
        results = [CheckResult("uji", Status.OK, "detail")]
        text = format_report(results)
        assert "OK" in text
        assert "Ringkasan" in text

    def test_laporan_menandai_kegagalan(self) -> None:
        results = [CheckResult("uji", Status.FAIL, "detail", "perbaiki")]
        assert "BELUM siap" in format_report(results)
