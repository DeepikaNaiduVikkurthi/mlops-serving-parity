"""Validation-before-import adapters for MLflow, Vertex AI, and AWS SageMaker."""

from __future__ import annotations

from typing import Any

from mlops_serving_parity.attestation import ArtifactManifest


class AdapterValidationError(ValueError):
    """Raised when optional MLOps cloud/registry adapters receive invalid inputs."""


def register_mlflow_attested_model(
    manifest: ArtifactManifest,
    *,
    tracking_uri: str,
) -> Any:
    """Validate manifest digests and tracking URI BEFORE importing mlflow."""
    if not tracking_uri or not tracking_uri.strip():
        raise AdapterValidationError("tracking_uri must be non-empty")
    if len(manifest.weight_sha256) != 64 or len(manifest.schema_sha256) != 64:
        raise AdapterValidationError("manifest SHA-256 digests must be 64 hex chars")

    import mlflow  # type: ignore[import-not-found]

    mlflow.set_tracking_uri(tracking_uri)
    with mlflow.start_run(run_name=f"attest-{manifest.version}") as run:
        mlflow.set_tags(
            {
                "model_name": manifest.model_name,
                "weight_sha256": manifest.weight_sha256,
                "schema_sha256": manifest.schema_sha256,
            }
        )
        return run.info.run_id


def deploy_vertex_attested_endpoint(
    manifest: ArtifactManifest,
    *,
    project_id: str,
    location: str,
    endpoint_id: str,
) -> Any:
    """Validate GCP project/location/endpoint BEFORE importing google.cloud.aiplatform."""
    if not project_id.strip() or not location.strip() or not endpoint_id.strip():
        raise AdapterValidationError("project_id, location, and endpoint_id must be non-empty")
    if len(manifest.weight_sha256) != 64:
        raise AdapterValidationError("manifest weight_sha256 must be 64 hex chars")

    from google.cloud import aiplatform  # type: ignore[import-not-found]

    aiplatform.init(project=project_id, location=location)
    return aiplatform.Endpoint(endpoint_id)


def describe_sagemaker_endpoint_config(
    endpoint_name: str,
    *,
    region_name: str = "us-east-1",
) -> Any:
    """Validate AWS SageMaker endpoint parameters BEFORE importing boto3."""
    if not endpoint_name or not endpoint_name.strip():
        raise AdapterValidationError("endpoint_name must be non-empty")
    if not region_name or not region_name.strip():
        raise AdapterValidationError("region_name must be non-empty")

    import boto3  # type: ignore[import-not-found]

    client = boto3.client("sagemaker", region_name=region_name)
    return client.describe_endpoint(EndpointName=endpoint_name)
