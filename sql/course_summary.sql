SELECT c.course_id, c.title, t.display_name AS teacher, c.capacity,
       (SELECT COUNT(*) FROM enrollment e
        WHERE e.course_id = c.course_id) AS enrolled,
       (SELECT COUNT(*) FROM material m
        WHERE m.course_id = c.course_id AND m.visibility = 'course'
          AND m.owner_id = c.teacher_id) AS public_materials
FROM course c
JOIN course_user t ON t.user_id = c.teacher_id
ORDER BY c.course_id;
