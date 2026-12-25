CREATE TABLE IF NOT EXISTS course_user(
 id INT PRIMARY KEY, login_name VARCHAR(32) NOT NULL UNIQUE, password_hash VARCHAR(255) NOT NULL,
 display_name VARCHAR(40) NOT NULL, user_role VARCHAR(12) NOT NULL CHECK(user_role IN ('teacher','student','personal')),
 bio VARCHAR(200) NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS course(
 id INT PRIMARY KEY AUTO_INCREMENT, code VARCHAR(24) NOT NULL UNIQUE, title VARCHAR(100) NOT NULL,
 teacher_id INT NOT NULL, capacity INT NOT NULL CHECK(capacity BETWEEN 1 AND 999), description VARCHAR(400) NOT NULL,
 active INT NOT NULL DEFAULT 1, INDEX owner_courses(teacher_id,active), FOREIGN KEY(teacher_id) REFERENCES course_user(id)
);
CREATE TABLE IF NOT EXISTS enrollment(
 course_id INT NOT NULL, student_id INT NOT NULL, active INT NOT NULL, generation INT NOT NULL,
 PRIMARY KEY(course_id,student_id), INDEX my_classes(student_id,active),
 FOREIGN KEY(course_id) REFERENCES course(id), FOREIGN KEY(student_id) REFERENCES course_user(id)
);
CREATE TABLE IF NOT EXISTS material(
 id INT PRIMARY KEY AUTO_INCREMENT, owner_id INT NOT NULL, course_id INT, title VARCHAR(200) NOT NULL,
 visibility VARCHAR(12) NOT NULL CHECK(visibility IN ('course','personal')), kind VARCHAR(15) NOT NULL,
 current_version INT NOT NULL CHECK(current_version>0), deleted INT NOT NULL DEFAULT 0,
 created_key VARCHAR(80) NOT NULL, updated BIGINT NOT NULL, UNIQUE KEY once_only(owner_id,created_key),
 INDEX by_owner(owner_id,deleted,updated), INDEX by_class(course_id,visibility,deleted),
 FOREIGN KEY(owner_id) REFERENCES course_user(id), FOREIGN KEY(course_id) REFERENCES course(id)
);
CREATE TABLE IF NOT EXISTS material_revision(
 material_id INT NOT NULL, version_no INT NOT NULL, filename VARCHAR(600) NOT NULL, content_hash CHAR(64) NOT NULL,
 size_bytes BIGINT NOT NULL, created BIGINT NOT NULL, created_by INT NOT NULL, note VARCHAR(240) NOT NULL,
 PRIMARY KEY(material_id,version_no), INDEX file_hash(content_hash),
 FOREIGN KEY(material_id) REFERENCES material(id), FOREIGN KEY(created_by) REFERENCES course_user(id)
);
CREATE TABLE IF NOT EXISTS evidence(
 id BIGINT PRIMARY KEY AUTO_INCREMENT, material_id INT NOT NULL, version_no INT NOT NULL,
 seq_no INT NOT NULL, track VARCHAR(16) NOT NULL, locator VARCHAR(100) NOT NULL, page_no INT,
 t0 DOUBLE,t1 DOUBLE, content TEXT NOT NULL, UNIQUE KEY at_position(material_id,version_no,track,seq_no),
 FOREIGN KEY(material_id,version_no) REFERENCES material_revision(material_id,version_no)
);
CREATE TABLE IF NOT EXISTS bge_zh(
 evidence_id BIGINT PRIMARY KEY, pipeline VARCHAR(96) NOT NULL, embedding VECTOR(512) NOT NULL,
 FOREIGN KEY(evidence_id) REFERENCES evidence(id)
);
CREATE TABLE IF NOT EXISTS index_work(
 id INT PRIMARY KEY AUTO_INCREMENT, material_id INT NOT NULL, version_no INT NOT NULL,
 track VARCHAR(16) NOT NULL, pipeline VARCHAR(96) NOT NULL, state VARCHAR(16) NOT NULL,
 lease_id VARCHAR(32), lease_until BIGINT, attempts INT NOT NULL DEFAULT 0, detail VARCHAR(200) NOT NULL DEFAULT '',
 UNIQUE KEY per_job(material_id,version_no,track,pipeline), INDEX queue_order(state,lease_until,id),
 FOREIGN KEY(material_id,version_no) REFERENCES material_revision(material_id,version_no)
);
CREATE TABLE IF NOT EXISTS edit_proposal(
 id CHAR(32) PRIMARY KEY, author_id INT NOT NULL, target_id INT NOT NULL, expected_version INT NOT NULL,
 anchor_json TEXT NOT NULL, instruction TEXT NOT NULL, replacement TEXT NOT NULL, ticket_hash CHAR(64) NOT NULL,
 state VARCHAR(20) NOT NULL, request_id VARCHAR(80) NOT NULL, applied_version INT, expires_at BIGINT NOT NULL,
 UNIQUE KEY by_request(author_id,request_id), INDEX inbox(author_id,state),
 FOREIGN KEY(author_id) REFERENCES course_user(id), FOREIGN KEY(target_id,expected_version) REFERENCES material_revision(material_id,version_no)
);
CREATE TABLE IF NOT EXISTS proposal_source(
 proposal_id CHAR(32) NOT NULL, evidence_id BIGINT NOT NULL, stamp VARCHAR(64) NOT NULL,
 PRIMARY KEY(proposal_id,evidence_id), FOREIGN KEY(proposal_id) REFERENCES edit_proposal(id), FOREIGN KEY(evidence_id) REFERENCES evidence(id)
);
CREATE TABLE IF NOT EXISTS activity(
 id BIGINT PRIMARY KEY AUTO_INCREMENT, user_id INT NOT NULL, action VARCHAR(36) NOT NULL, subject VARCHAR(80) NOT NULL,
 detail TEXT NOT NULL, created BIGINT NOT NULL, FOREIGN KEY(user_id) REFERENCES course_user(id), INDEX my_events(user_id,id)
);

CREATE TABLE IF NOT EXISTS source_binding(
 owner_id INT NOT NULL, provider VARCHAR(24) NOT NULL, source_key CHAR(64) NOT NULL, relative_path VARCHAR(600) NOT NULL,
 material_id INT NOT NULL, synced_hash CHAR(64) NOT NULL, status VARCHAR(16) NOT NULL, last_sync BIGINT NOT NULL,
 PRIMARY KEY(owner_id,provider,source_key), INDEX per_binding(material_id),
 FOREIGN KEY(material_id) REFERENCES material(id), FOREIGN KEY(owner_id) REFERENCES course_user(id)
);
CREATE TABLE IF NOT EXISTS siglip2_base(
 evidence_id BIGINT PRIMARY KEY, pipeline VARCHAR(96) NOT NULL, embedding VECTOR(768) NOT NULL,
 FOREIGN KEY(evidence_id) REFERENCES evidence(id)
);
CREATE TABLE IF NOT EXISTS yamnet_events(
 evidence_id BIGINT PRIMARY KEY, pipeline VARCHAR(96) NOT NULL, embedding VECTOR(521) NOT NULL,
 FOREIGN KEY(evidence_id) REFERENCES evidence(id)
);
CREATE TABLE IF NOT EXISTS connector_grant(
 id CHAR(32) PRIMARY KEY, owner_id INT NOT NULL, secret_hash CHAR(64) NOT NULL UNIQUE, scope_json TEXT NOT NULL,
 active INT NOT NULL, expires BIGINT NOT NULL, FOREIGN KEY(owner_id) REFERENCES course_user(id)
);
CREATE TABLE IF NOT EXISTS work_turn(
 id CHAR(32) PRIMARY KEY, owner_id INT NOT NULL, room CHAR(32) NOT NULL, scope_json TEXT NOT NULL,
 question TEXT NOT NULL, result_json MEDIUMTEXT NOT NULL, created BIGINT NOT NULL,
 INDEX resume_chat(owner_id,room,created), FOREIGN KEY(owner_id) REFERENCES course_user(id)
);
CREATE TABLE IF NOT EXISTS annotation(
 id CHAR(32) PRIMARY KEY, owner_id INT NOT NULL, material_id INT NOT NULL, version_no INT NOT NULL,
 stamp INT NOT NULL, selector TEXT NOT NULL, body TEXT NOT NULL, created BIGINT NOT NULL,
 FOREIGN KEY(material_id,version_no) REFERENCES material_revision(material_id,version_no),
 FOREIGN KEY(owner_id) REFERENCES course_user(id), INDEX my_notes(owner_id,material_id)
);
CREATE TABLE IF NOT EXISTS preference(
 id CHAR(32) PRIMARY KEY, owner_id INT NOT NULL, course_id INT, body VARCHAR(600) NOT NULL, origin VARCHAR(60) NOT NULL, updated BIGINT NOT NULL,
 FOREIGN KEY(course_id) REFERENCES course(id), FOREIGN KEY(owner_id) REFERENCES course_user(id), INDEX my_choices(owner_id,course_id)
);
