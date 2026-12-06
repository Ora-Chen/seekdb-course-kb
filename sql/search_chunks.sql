SELECT m.material_id, ch.chunk_id, m.title, ch.locator, ch.content,
       COSINE_DISTANCE(ch.embedding, %s) AS distance
FROM enrollment e
JOIN course c ON c.course_id = e.course_id
JOIN material m ON m.course_id = c.course_id
JOIN material_chunk ch ON ch.material_id = m.material_id
                     AND ch.version_no = m.current_version
WHERE e.student_id = %s AND c.course_id = %s
  AND ((m.visibility = 'course' AND m.owner_id = c.teacher_id)
       OR (m.visibility = 'personal' AND m.owner_id = e.student_id))
ORDER BY distance, ch.chunk_id
LIMIT 3;
