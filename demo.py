"""在一次性 SeekDB 实例中复现课程统计与资料检索示例。"""
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

import pylibseekdb
import pymysql

SQL = Path(__file__).resolve().parent / "sql"


def read_sql(name):
    return (SQL / name).read_text(encoding="utf-8")


def search(cursor, student_id, course_id):
    cursor.execute(read_sql("search_chunks.sql"), ("[1,0,0]", student_id, course_id))
    return cursor.fetchall()


def run_demo(cursor):
    for name in ("01_schema.sql", "02_seed.sql"):
        for statement in read_sql(name).split(";"):
            if statement.strip():
                cursor.execute(statement)

    cursor.execute(read_sql("course_summary.sql"))
    summary = cursor.fetchall()
    assert [(row["enrolled"], row["public_materials"]) for row in summary] == [(2, 1), (0, 1)]
    for row in summary:
        print(f'{row["title"]}：已选 {row["enrolled"]}/{row["capacity"]} 人，公共资料 {row["public_materials"]} 份')

    for student_id, expected in [(2, [1001, 1002]), (3, [1003, 1001])]:
        rows = search(cursor, student_id, 10)
        assert [row["chunk_id"] for row in rows] == expected
        print(f"学生 {student_id} 的引用候选：")
        for row in rows:
            print(f'  {row["title"]}（{row["locator"]}）　{row["content"]}')

    assert not search(cursor, 2, 20)
    cursor.execute("DELETE FROM enrollment WHERE course_id = 10 AND student_id = 2")
    assert not search(cursor, 2, 10)
    assert len(search(cursor, 3, 10)) == 2
    print("已核对未选课、退课后的空结果，以及同班其他学生的可见范围。")


@contextmanager
def temporary_database_directory():
    # Windows 上后台进程关闭稍晚，待它释放数据文件后再清理目录。
    temp = TemporaryDirectory(prefix="course-kb-")
    try:
        yield Path(temp.name) / "db"
    finally:
        deadline = monotonic() + 30
        while True:
            try:
                temp.cleanup()
                break
            except PermissionError:
                if monotonic() >= deadline:
                    raise
                sleep(0.25)


if __name__ == "__main__":
    with temporary_database_directory() as db_path:
        with closing(pylibseekdb.open(str(db_path))) as database:
            with pymysql.connect(
                **database.connection_options(),
                database="test",
                autocommit=True,
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
            ) as connection:
                with connection.cursor() as cursor:
                    run_demo(cursor)
