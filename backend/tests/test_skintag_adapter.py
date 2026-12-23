import os
import pytest
from app.services.skintag_adapter import scores
from app.services.screening import receive_screening
from app.models.screening import ScreeningRequest
from tests.test_triage import payload
from tests.image_samples import image_bytes


def test_logits():
    torch = pytest.importorskip("torch")
    for bad in ([[0]], [[0,1,2]], [[float("nan"), 0]], [[0, float("inf")]]):
        with pytest.raises(ValueError):
            scores(torch.tensor(bad))
    assert scores(torch.zeros(1,2)) == [{"label":"Benign","score":.5},{"label":"Malignant","score":.5}]


@pytest.mark.skipif(os.getenv("TEST_SKINTAG") != "1", reason="requires cached model")
def test_real_pipeline(monkeypatch):
    monkeypatch.setenv("ENABLE_IMAGE_MODEL","true")
    monkeypatch.setenv("MODEL_MODE","local")
    result = receive_screening(ScreeningRequest.model_validate(payload(bleeding=True)), image_bytes(), "image/png")
    assert result.model_outputs.inference_success, result.model_outputs
    assert result.referral_level == "PRIORITY_REVIEW" and result.human_review_required
    assert result.contradiction.status == "COMPARISON_UNAVAILABLE"
