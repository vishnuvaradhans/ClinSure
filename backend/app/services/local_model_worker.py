"""Offline process. No patient data on disk or in diagnostic output."""
import io
import json
import sys

from PIL import Image
from app.services.skintag_adapter import predict


def main():
    try:
        with Image.open(io.BytesIO(sys.stdin.buffer.read())) as image:
            result = predict(image, *sys.argv[1:3])
    except MemoryError:
        return 3
    except ValueError:
        return 2
    except (OSError, RuntimeError, ImportError, KeyError):
        return 1
    print(json.dumps(result, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
