import datetime

import airflow

from airflow.contrib.operators import gcs_to_bq
from airflow.operators.email_operator import EmailOperator

from airflow.operators.python_operator import PythonOperator

from handDexterity import dexterity_measures

in_file_name = "{{ dag_run.conf['name'] }}"
in_bucket = "{{ dag_run.conf['bucket'] }}"
out_bucket = "hf-reports"
raw_data_table = "raw_test_data.raw_data"
report_table = "raw_test_data.hf-reports"


with airflow.DAG(
        'hand_function_report_pipeline',
        start_date=datetime.datetime(2021, 1, 1),
        # Not scheduled, trigger only
        schedule_interval=None) as dag:

    # Load raw data from GCS to BQ
    task_GCStoBQ = gcs_to_bq.GoogleCloudStorageToBigQueryOperator(
        task_id='GCStoBQ',
        bucket=in_bucket ,
        source_objects=[ in_file_name ],
        destination_project_dataset_table= raw_data_table,
        schema_fields=[
            {"name": "tnum", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "index", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "SubNum", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "SessID", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "SubjType", "type": "STRING", "mode": "REQUIRED"},
            {"name": "Sex", "type": "STRING", "mode": "REQUIRED"},
            {"name": "DomHand", "type": "STRING", "mode": "REQUIRED"},
            {"name": "Year", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "Month", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "Day", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "Hour", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "Minute", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "Run", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "trialtype_int", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "trialtype", "type": "STRING", "mode": "REQUIRED"},
            {"name": "target", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "forcelevel", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "hand", "type": "STRING", "mode": "REQUIRED"},
            {"name": "Timestamp", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "ToggleVal", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "ToggleVal_Check", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "NormSpoiled", "type": "STRING", "mode": "REQUIRED"},
            {"name": "MVF_Score", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "level", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "lower", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "upper", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "holdduration", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "thevars_totduration", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "AREA_FORCE", "type": "STRING", "mode": "REQUIRED"},
            {"name": "F1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F3", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F4", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F5", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F6", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F7", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F8", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F9", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "F10", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "AREA", "type": "STRING", "mode": "REQUIRED"},
            {"name": "AF1", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF2", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF3", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF4", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF5", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF6", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF7", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF8", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF9", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "AF10", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "PEAK_FORCE", "type": "STRING", "mode": "REQUIRED"},
            {"name": "PFF1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF3", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF4", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF5", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF6", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF7", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF8", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF9", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PFF10", "type": "FLOAT", "mode": "REQUIRED"}
        ],
        source_format='CSV',
        #GZIP or NONE
        compression='NONE',
        create_disposition='CREATE_IF_NEEDED',
        skip_leading_rows=0,
        # WRITE_DISPOSITION_UNSPECIFIED, WRITE_EMPTY, WRITE_TRUNCATE, WRITE_APPEND
        write_disposition='WRITE_APPEND',
        field_delimiter=',',
        max_bad_records=0,
        quote_character=None,
        ignore_unknown_values=False,
        allow_quoted_newlines=False,
        allow_jagged_rows=False,
        encoding='UTF-8',
        max_id_key=None,
        autodetect=False
        )
    
    # Extract and transform uploaded file
    task_generate_report = PythonOperator(
        task_id='generate_report',
        python_callable=dexterity_measures.ETL_GCS,
        op_kwargs={'file_name': in_file_name, 'in_bucket': in_bucket, 'out_bucket': out_bucket}
    )

    # Load report from GCS to BQ
    task_report_to_BQ = gcs_to_bq.GoogleCloudStorageToBigQueryOperator(
        task_id='report_to_BQ',
        bucket=out_bucket,
        #source_objects=[ out_file_name ],
        source_objects=[ "HF_{{ ti.xcom_pull(task_ids='generate_report', key='test_id') }}_report.csv" ],
        destination_project_dataset_table= report_table,
        schema_fields=[
            {"name": "SubjType", "type": "STRING", "mode": "REQUIRED"},
            {"name": "SubNum", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "SessID", "type": "INTEGER", "mode": "REQUIRED"},
            {"name": "TarF1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "TarF2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "DevF1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "DevF2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PropDevF1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "PropDevF2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "RTF1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "RTF2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "Slope", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "Pos_Slope", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "Idx_nlog", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "Idx_nlog10", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F3", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F4", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F5", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F6", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F7", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F8", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F9", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P1F10", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F3", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F4", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F5", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F6", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F7", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F8", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F9", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "P2F10", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF1", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF2", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF3", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF4", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF5", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF6", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF7", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF8", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF9", "type": "FLOAT", "mode": "REQUIRED"},
            {"name": "MVFPTF10", "type": "FLOAT", "mode": "REQUIRED"}
        ],
        source_format='CSV',
        #GZIP or NONE
        compression='NONE',
        create_disposition='CREATE_IF_NEEDED',
        skip_leading_rows=1,
        # WRITE_DISPOSITION_UNSPECIFIED, WRITE_EMPTY, WRITE_TRUNCATE, WRITE_APPEND
        write_disposition='WRITE_APPEND',
        field_delimiter=',',
        max_bad_records=0,
        quote_character=None,
        ignore_unknown_values=False,
        allow_quoted_newlines=False,
        allow_jagged_rows=False,
        encoding='UTF-8',
        max_id_key=None,
        autodetect=False
        )

    task_send_email = EmailOperator(
        task_id='send_email',
        conn_id='sendgrid_default',
        # You can specify more than one recipient with a list.
        to='handdexterityproject.uwo@gmail.com',
        subject="Hand Function Report Available for {{ ti.xcom_pull(task_ids='generate_report', key='test_id') }}",
        html_content="<html><body><p><h2>Report generation completed successfully.</h2></p>"
                            f"<p>File Located at: gs://{out_bucket}"
                            "/HF_{{ ti.xcom_pull(task_ids='generate_report', key='test_id') }}_report.csv</p>"
                            "</body></html>",
        dag=dag,
        )
    

    task_GCStoBQ >> task_generate_report >> task_report_to_BQ >> task_send_email