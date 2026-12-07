"""Read-only load test for the isolated ChaskiPe Compose laboratory."""
from locust import HttpUser, between, task


class ConsultaFrases(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        if self.host != "http://proxy:8080":
            raise ValueError("Esta prueba solo permite http://proxy:8080 en el laboratorio")

    @task
    def consultar_frases(self):
        with self.client.get(
            "/api/v1/phrases", name="Consultar frases", timeout=10,
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
