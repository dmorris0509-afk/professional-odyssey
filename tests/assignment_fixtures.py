import os, subprocess

REVIEWER = "00000000-0000-0000-0000-000000000003"
ADJUDICATOR = "00000000-0000-0000-0000-000000000004"
ADMIN = "00000000-0000-0000-0000-000000000005"
CONTAINER = os.environ.get("PO_DB_CONTAINER", "professional-odyssey-local-db")

def assign(case_type, case_id, actor):
    if case_type not in {"submission_review", "achievement_adjudication", "appeal_review"}:
        raise ValueError("invalid_case_type")
    if actor not in {REVIEWER, ADJUDICATOR, ADMIN}:
        raise ValueError("invalid_test_actor")
    sql = (
        "insert into private.case_assignments(case_type,case_id,assignee_user_id,assigned_by,assignment_reason) "
        f"values ('{case_type}','{case_id}','{actor}','00000000-0000-0000-0000-000000000005','test fixture assignment') "
        "on conflict do nothing;"
    )
    subprocess.run(["docker","exec",CONTAINER,"psql","-X","-v","ON_ERROR_STOP=1","-U","po_local","-d","professional_odyssey","-c",sql],
                   check=True, capture_output=True, text=True)
