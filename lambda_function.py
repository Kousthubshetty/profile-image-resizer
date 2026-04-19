import json
import os
import logging
import urllib.parse
from io import BytesIO

import boto3
from PIL import Image

s3 = boto3.client("s3")

logger = logging.getLogger()
logger.setLevel(logging.INFO)

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
with open(CONFIG_PATH) as f:
    CONFIG = json.load(f)

SOURCE_PREFIX = CONFIG["s3"]["source_prefix"]
DEST_PREFIX = CONFIG["s3"]["destination_prefix"]
THUMB_WIDTH = CONFIG["thumbnail"]["max_width"]
THUMB_HEIGHT = CONFIG["thumbnail"]["max_height"]
THUMB_QUALITY = CONFIG["thumbnail"]["quality"]
THUMB_FORMAT = CONFIG["thumbnail"]["format"]
THUMB_CONTENT_TYPE = CONFIG["thumbnail"]["content_type"]
CACHE_CONTROL = CONFIG["cache_control"]


def lambda_handler(event, context):
    record = event["Records"][0]

    bucket = record["s3"]["bucket"]["name"]
    key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

    logger.info(f"Incoming file: {key}")

    if not key.startswith(SOURCE_PREFIX):
        logger.info("Skipping non-original file")
        return

    filename = os.path.basename(key)

    response = s3.get_object(Bucket=bucket, Key=key)
    image_data = response["Body"].read()

    image = Image.open(BytesIO(image_data))
    image = image.convert("RGB")
    image.thumbnail((THUMB_WIDTH, THUMB_HEIGHT))

    buffer = BytesIO()
    image.save(buffer, format=THUMB_FORMAT, quality=THUMB_QUALITY)
    buffer.seek(0)

    thumbnail_key = f"{DEST_PREFIX}{filename}"

    s3.put_object(
        Bucket=bucket,
        Key=thumbnail_key,
        Body=buffer,
        ContentType=THUMB_CONTENT_TYPE,
        CacheControl=CACHE_CONTROL,
    )

    logger.info(f"Thumbnail created: {thumbnail_key}")

    return {
        "statusCode": 200,
        "body": {"original": key, "thumbnail": thumbnail_key},
    }
