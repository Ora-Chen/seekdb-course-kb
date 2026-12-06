CREATE TABLE course_user (
    user_id INT PRIMARY KEY,
    display_name VARCHAR(80) NOT NULL,
    user_role VARCHAR(10) NOT NULL CHECK (user_role IN ('teacher', 'student'))
);

CREATE TABLE course (
    course_id INT PRIMARY KEY,
    title VARCHAR(120) NOT NULL,
    teacher_id INT NOT NULL,
    capacity INT NOT NULL CHECK (capacity > 0),
    FOREIGN KEY (teacher_id) REFERENCES course_user(user_id)
);

CREATE TABLE enrollment (
    course_id INT NOT NULL,
    student_id INT NOT NULL,
    PRIMARY KEY (course_id, student_id),
    FOREIGN KEY (course_id) REFERENCES course(course_id),
    FOREIGN KEY (student_id) REFERENCES course_user(user_id)
);

CREATE TABLE material (
    material_id INT PRIMARY KEY,
    course_id INT NOT NULL,
    owner_id INT NOT NULL,
    title VARCHAR(160) NOT NULL,
    visibility VARCHAR(10) NOT NULL CHECK (visibility IN ('course', 'personal')),
    current_version INT NOT NULL CHECK (current_version > 0),
    INDEX idx_material_course_owner (course_id, owner_id),
    FOREIGN KEY (course_id) REFERENCES course(course_id),
    FOREIGN KEY (owner_id) REFERENCES course_user(user_id)
);

CREATE TABLE material_chunk (
    chunk_id INT PRIMARY KEY,
    material_id INT NOT NULL,
    version_no INT NOT NULL,
    locator VARCHAR(40) NOT NULL,
    content VARCHAR(2000) NOT NULL,
    embedding VECTOR(3) NOT NULL,
    FOREIGN KEY (material_id) REFERENCES material(material_id)
);
