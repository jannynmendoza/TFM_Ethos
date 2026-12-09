import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main


class TestBuscarCompras(unittest.TestCase):
    def test_builds_schema_filters_and_excludes_sensitive_columns(self):
        response = MagicMock()
        response.json.return_value = [{"uuid": "test-row"}]
        client = MagicMock()
        client.__enter__.return_value = client
        client.get.return_value = response

        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://example.invalid",
                "SUPABASE_ANON_KEY": "test-only-not-a-real-key",
            },
            clear=True,
        ), patch("httpx.Client", return_value=client):
            result = main.buscar_compras(
                proveedor="Proveedor demo",
                categoria="Limpieza",
                cod_categoria="123",
                tipo_pedido="Servicio",
                cod_centro="001",
                centro="Madrid",
                importe_minimo=10,
                importe_maximo=99,
            )

        params = client.get.call_args.kwargs["params"]
        self.assertEqual(result["filas"], [{"uuid": "test-row"}])
        self.assertEqual(params["limit"], "50")
        self.assertEqual(
            params["select"],
            "uuid,Fecha_contable,Tipo_pedido,Importe,Cod_categoria,"
            "Descripcion_categoria,Cod_centro,Centro,Proveedor",
        )
        self.assertNotIn("CIF", params["select"])
        self.assertNotIn("Comprador", params["select"])
        self.assertEqual(params["and"], "(Importe.gte.10,Importe.lte.99)")
        self.assertEqual(params["Proveedor"], "ilike.*Proveedor demo*")
        self.assertEqual(params["Descripcion_categoria"], "ilike.*Limpieza*")
        self.assertEqual(params["Cod_categoria"], "eq.123")
        self.assertEqual(params["Tipo_pedido"], "ilike.*Servicio*")
        self.assertEqual(params["Cod_centro"], "eq.001")
        self.assertEqual(params["Centro"], "ilike.*Madrid*")

    def test_reports_missing_supabase_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            result = main.buscar_compras()

        self.assertEqual(
            result,
            {
                "error": "Faltan SUPABASE_URL y SUPABASE_ANON_KEY",
                "filas": [],
            },
        )

    def test_rejects_reversed_amount_range(self):
        with patch.dict(
            os.environ,
            {
                "SUPABASE_URL": "https://example.invalid",
                "SUPABASE_ANON_KEY": "test-only-not-a-real-key",
            },
            clear=True,
        ), self.assertRaises(ValueError):
            main.buscar_compras(importe_minimo=100, importe_maximo=10)


if __name__ == "__main__":
    unittest.main()
