"""Three fixed read-only statements. The isolated classroom instance is the only caller."""
from core import TEST, PORT, ROOT, DATA, need, rows, now

QUERIES = {
    'enrollment': """SELECT course_id, student_id, active, generation
FROM enrollment
WHERE course_id = 1 AND student_id = %s""",
    'versions': """SELECT m.id, m.owner_id, m.visibility,
       m.current_version, r.version_no, LEFT(r.content_hash,12) AS digest
FROM material m
JOIN material_revision r ON r.material_id = m.id
JOIN course k ON k.id = m.course_id
LEFT JOIN enrollment a ON a.course_id = k.id AND a.student_id = %s
WHERE k.id = 1 AND k.code = 'CS301' AND k.teacher_id = 1
  AND k.active = 1 AND m.deleted = 0
  AND ((m.visibility = 'personal' AND m.owner_id = %s
        AND m.created_key = 'demo-note')
    OR (m.visibility = 'course' AND m.owner_id = k.teacher_id
        AND m.created_key = 'demo-book' AND r.version_no = m.current_version
        AND (k.teacher_id = %s OR a.active = 1)))
ORDER BY m.id, r.version_no DESC LIMIT 8""",
    'counts': """SELECT k.code, k.capacity,
       COUNT(DISTINCT a.student_id) AS students,
       COUNT(DISTINCT m.id) AS lectures
FROM course k
LEFT JOIN enrollment a ON a.course_id = k.id AND a.active = 1
LEFT JOIN material m ON m.course_id = k.id AND m.owner_id = k.teacher_id
     AND m.visibility = 'course' AND m.deleted = 0
WHERE k.id = 1 AND k.code = 'CS301' AND k.teacher_id = 1
  AND k.active = 1 AND (k.teacher_id = %s OR EXISTS
    (SELECT 1 FROM enrollment s WHERE s.course_id = k.id
     AND s.student_id = %s AND s.active = 1))
GROUP BY k.id, k.code, k.capacity"""
}

def inspect(c, u, data):
    need((PORT, DATA) == ((17891, ROOT/'.preview-test') if TEST else (17890, ROOT/'.preview')) and u in (1, 2, 3), '仅限隔离课堂演示。', 403)
    need(set(data) == {'query'} and data['query'] in QUERIES, '请选择预置查询。')
    sql = QUERIES[data['query']]
    values = (u,) * sql.count('%s')
    result = rows(c, sql, *values)
    return dict(sql=c.mogrify(sql, values), records=result, time=now())
