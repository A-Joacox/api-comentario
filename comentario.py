import boto3
import uuid
import os
import json
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    # Entrada (json)
    logger.info("event: %s", event)

    # Support both API Gateway proxied body (string) and already-parsed dict
    body = event.get('body', {})
    if isinstance(body, str):
        try:
            body = json.loads(body)
        except Exception:
            body = {}

    tenant_id = body.get('tenant_id')
    texto = body.get('texto')
    if tenant_id is None or texto is None:
        return {
            'statusCode': 400,
            'body': json.dumps({'message': 'tenant_id and texto required'})
        }
    nombre_tabla = os.environ["TABLE_NAME"]
    # Proceso
    uuidv1 = str(uuid.uuid1())
    comentario = {
        'tenant_id': tenant_id,
        'uuid': uuidv1,
        'detalle': {
          'texto': texto
        }
    }
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table(nombre_tabla)
    response = table.put_item(Item=comentario)
    # --- Ingesta Push: write comentario JSON to stage-specific S3 bucket ---
    try:
        s3 = boto3.client('s3')
        ingest_bucket = os.environ.get('INGEST_BUCKET')
        if ingest_bucket:
            key = f"{tenant_id}/{uuidv1}.json"
            s3.put_object(
                Bucket=ingest_bucket,
                Key=key,
                Body=json.dumps(comentario),
                ContentType='application/json'
            )
            logger.info("Wrote comentario to s3://%s/%s", ingest_bucket, key)
        else:
            logger.warning('INGEST_BUCKET not set; skipping S3 write')
    except Exception as e:
        # Log error but don't fail the entire function (depending on needs you may want to fail)
        logger.exception('Failed to write comentario to S3: %s', e)
    # Salida (json)
    print(comentario)
    return {
        'statusCode': 200,
        'comentario': comentario,
        'response': response
    }
