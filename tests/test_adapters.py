"""Validation-before-import tests for MLflow, Vertex AI, and AWS SageMaker adapters."""

from __future__ import annotations

import unittest

from mlops_serving_parity.adapters import (
    AdapterValidationError,
    deploy_vertex_attested_endpoint,
    describe_sagemaker_endpoint_config,
    register_mlflow_attested_model,
)
from mlops_serving_parity.attestation import ArtifactManifest, compute_artifact_digest


class TestAdapters(unittest.TestCase):
    def setUp(self) -> None:
        self.valid_manifest = compute_artifact_digest(b"weights", ("f1", "f2"))
        self.bad_manifest = ArtifactManifest("m", "v1", "short-hash", "short-hash")

    def test_mlflow_validation_before_import(self) -> None:
        with self.assertRaises(AdapterValidationError):
            register_mlflow_attested_model(self.valid_manifest, tracking_uri=" ")
        with self.assertRaises(AdapterValidationError):
            register_mlflow_attested_model(self.bad_manifest, tracking_uri="http://mlflow:5000")

    def test_mlflow_missing_dependency(self) -> None:
        with self.assertRaises(ModuleNotFoundError):
            register_mlflow_attested_model(self.valid_manifest, tracking_uri="http://mlflow:5000")

    def test_vertex_validation_before_import(self) -> None:
        with self.assertRaises(AdapterValidationError):
            deploy_vertex_attested_endpoint(
                self.valid_manifest, project_id="", location="us-central1", endpoint_id="ep-1"
            )
        with self.assertRaises(AdapterValidationError):
            deploy_vertex_attested_endpoint(
                self.bad_manifest, project_id="proj", location="us-central1", endpoint_id="ep-1"
            )

    def test_vertex_missing_dependency(self) -> None:
        with self.assertRaises(ModuleNotFoundError):
            deploy_vertex_attested_endpoint(
                self.valid_manifest, project_id="proj", location="us-central1", endpoint_id="ep-1"
            )

    def test_sagemaker_validation_before_import(self) -> None:
        with self.assertRaises(AdapterValidationError):
            describe_sagemaker_endpoint_config(" ")
        with self.assertRaises(AdapterValidationError):
            describe_sagemaker_endpoint_config("ep-prod", region_name=" ")

    def test_sagemaker_missing_dependency(self) -> None:
        with self.assertRaises(ModuleNotFoundError):
            describe_sagemaker_endpoint_config("ep-prod", region_name="us-east-1")


if __name__ == "__main__":
    unittest.main()
