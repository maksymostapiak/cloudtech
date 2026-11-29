import boto3
import csv
import io
import json
import re
import urllib.parse
from datetime import datetime
import pg8000.native

csv_pattern = re.compile(r'^data_.*\.csv$')
json_pattern = re.compile(r'^config_.*\.json$')

def get_db_connection():
    return pg8000.native.Connection(
        user="admin",
        password="adminpassword",
        host="postgres-db",
        port=5432,
        database="lab_db"
    )

def insert_csv(conn, content, filename):
    reader = csv.DictReader(io.StringIO(content))
    inserted = 0
    for row in reader:
        conn.run(
            """
            INSERT INTO csv_data_records
                (external_id, organization_name, region, amount, record_date, source_file)
            VALUES
                (:external_id, :organization_name, :region, :amount, :record_date, :source_file)
            ON CONFLICT (external_id) DO NOTHING
            """,
            external_id=row["external_id"],
            organization_name=row["organization_name"],
            region=row.get("region"),
            amount=float(row["amount"]) if row.get("amount") else None,
            record_date=row.get("record_date") or None,
            source_file=filename
        )
        inserted += conn.row_count
    print(f"CSV {filename}: додано {inserted} нових записів (дублікати пропущено)")

def insert_json(conn, content, filename):
    data = json.loads(content)
    records = data if isinstance(data, list) else [data]
    inserted = 0
    for item in records:
        conn.run(
            """
            INSERT INTO json_reports
                (report_code, category, status, payload, source_file)
            VALUES
                (:report_code, :category, :status, :payload, :source_file)
            ON CONFLICT (report_code) DO NOTHING
            """,
            report_code=item["report_code"],
            category=item.get("category"),
            status=item.get("status"),
            payload=json.dumps(item.get("payload", {})),
            source_file=filename
        )
        inserted += conn.row_count
    print(f"JSON {filename}: додано {inserted} нових записів (дублікати пропущено)")

def lambda_handler(event, context):
    s3 = boto3.client('s3')
    conn = None

    try:
        conn = get_db_connection()

        for record in event['Records']:
            bucket = record['s3']['bucket']['name']
            key = urllib.parse.unquote_plus(record['s3']['object']['key'], encoding='utf-8')

            if key == 'incoming/':
                continue

            filename = key.split('/')[-1]
            name_parts = filename.rsplit('.', 1)
            base_name = name_parts[0]
            ext = f".{name_parts[1]}" if len(name_parts) > 1 else ""

            is_csv = bool(csv_pattern.match(filename))
            is_json = bool(json_pattern.match(filename))

            if is_csv or is_json:
                # Читаємо вміст файлу з S3
                response = s3.get_object(Bucket=bucket, Key=key)
                content = response['Body'].read().decode('utf-8')

                if is_csv:
                    insert_csv(conn, content, filename)
                else:
                    insert_json(conn, content, filename)

                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                new_key = f"processed/{base_name}_{timestamp}{ext}"
            else:
                new_key = f"ignored/{filename}"

            s3.copy_object(CopySource={'Bucket': bucket, 'Key': key}, Bucket=bucket, Key=new_key)
            s3.delete_object(Bucket=bucket, Key=key)
            print(f"Файл {filename} переміщено до {new_key}")

    finally:
        if conn:
            conn.close()

    return {'statusCode': 200, 'body': 'Success'}