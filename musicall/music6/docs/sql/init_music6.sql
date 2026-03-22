SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS music6
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_general_ci;

USE music6;

CREATE TABLE IF NOT EXISTS admins (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  username VARCHAR(50) NOT NULL,
  display_name VARCHAR(50) NOT NULL,
  password_salt VARCHAR(64) NOT NULL,
  password_hash VARCHAR(128) NOT NULL,
  status TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_admins_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS teachers (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  username VARCHAR(50) NOT NULL,
  display_name VARCHAR(50) NOT NULL,
  password_salt VARCHAR(64) NOT NULL,
  password_hash VARCHAR(128) NOT NULL,
  status TINYINT(1) NOT NULL DEFAULT 1,
  created_by_admin_id BIGINT UNSIGNED NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_teachers_username (username),
  KEY idx_teachers_status (status),
  CONSTRAINT fk_teachers_admin
    FOREIGN KEY (created_by_admin_id) REFERENCES admins(id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS students (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  grade_no TINYINT UNSIGNED NOT NULL,
  class_no TINYINT UNSIGNED NOT NULL,
  student_no SMALLINT UNSIGNED NOT NULL,
  display_name VARCHAR(100) NOT NULL,
  status TINYINT(1) NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_students_identity (grade_no, class_no, student_no),
  KEY idx_students_grade_class (grade_no, class_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS songs (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  song_code VARCHAR(64) NOT NULL,
  name VARCHAR(100) NOT NULL,
  bpm SMALLINT UNSIGNED NOT NULL,
  song_key VARCHAR(10) NOT NULL,
  prelude_seconds DECIMAL(6,2) NOT NULL DEFAULT 0.00,
  duration_seconds DECIMAL(6,2) NULL,
  backing_url VARCHAR(255) NULL,
  demo_url VARCHAR(255) NULL,
  score_json JSON NOT NULL,
  status TINYINT(1) NOT NULL DEFAULT 1,
  created_by_teacher_id BIGINT UNSIGNED NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_songs_song_code (song_code),
  KEY idx_songs_teacher (created_by_teacher_id),
  KEY idx_songs_status (status),
  CONSTRAINT fk_songs_teacher
    FOREIGN KEY (created_by_teacher_id) REFERENCES teachers(id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS student_scores (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  student_id BIGINT UNSIGNED NOT NULL,
  stage_code ENUM('stage1','stage2','stage3') NOT NULL,
  score_value DECIMAL(5,2) NOT NULL,
  rating VARCHAR(10) NULL,
  song_origin ENUM('system','teacher') NOT NULL DEFAULT 'system',
  system_song_id VARCHAR(64) NULL,
  teacher_song_id BIGINT UNSIGNED NULL,
  song_name_snapshot VARCHAR(100) NULL,
  detail_json JSON NULL,
  submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_scores_student_stage (student_id, stage_code),
  KEY idx_scores_stage_time (stage_code, submitted_at),
  KEY idx_scores_teacher_song (teacher_song_id),
  CONSTRAINT fk_scores_student
    FOREIGN KEY (student_id) REFERENCES students(id)
    ON DELETE CASCADE,
  CONSTRAINT fk_scores_teacher_song
    FOREIGN KEY (teacher_song_id) REFERENCES songs(id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO admins (
  username,
  display_name,
  password_salt,
  password_hash,
  status
) VALUES (
  'admin',
  '系统管理员',
  'music6_admin_20260321',
  'fc2c4cd91850cc769d19ad6ac998354d08ff6d22c39f36c97390a29691d151bb50bf249613c22c692e62860579a86f859d294f2acd2152fafbc0cdc6db8138ae',
  1
)
ON DUPLICATE KEY UPDATE
  display_name = VALUES(display_name),
  status = VALUES(status),
  updated_at = CURRENT_TIMESTAMP;

CREATE TEMPORARY TABLE tmp_grade (n TINYINT UNSIGNED PRIMARY KEY);
CREATE TEMPORARY TABLE tmp_class (n TINYINT UNSIGNED PRIMARY KEY);
CREATE TEMPORARY TABLE tmp_student (n SMALLINT UNSIGNED PRIMARY KEY);

INSERT INTO tmp_grade (n) VALUES
(1),(2),(3),(4),(5),(6),(7),(8),(9);

INSERT INTO tmp_class (n) VALUES
(1),(2),(3),(4),(5),(6),(7),(8),(9),(10),(11),(12),(13),(14),(15);

INSERT INTO tmp_student (n) VALUES
(1),(2),(3),(4),(5),(6),(7),(8),(9),(10),
(11),(12),(13),(14),(15),(16),(17),(18),(19),(20),
(21),(22),(23),(24),(25),(26),(27),(28),(29),(30),
(31),(32),(33),(34),(35),(36),(37),(38),(39),(40),
(41),(42),(43),(44),(45),(46),(47),(48),(49),(50),
(51),(52),(53),(54),(55),(56),(57),(58),(59),(60),
(61),(62),(63),(64),(65),(66),(67),(68),(69),(70),
(71),(72),(73),(74),(75),(76),(77),(78),(79),(80),
(81),(82),(83),(84),(85),(86),(87),(88),(89),(90),
(91),(92),(93),(94),(95),(96),(97),(98),(99),(100);

INSERT IGNORE INTO students (
  grade_no,
  class_no,
  student_no,
  display_name,
  status
)
SELECT
  g.n,
  c.n,
  s.n,
  CONCAT(g.n, '年级', c.n, '班', LPAD(s.n, 3, '0'), '号'),
  1
FROM tmp_grade g
CROSS JOIN tmp_class c
CROSS JOIN tmp_student s;

DROP TEMPORARY TABLE tmp_grade;
DROP TEMPORARY TABLE tmp_class;
DROP TEMPORARY TABLE tmp_student;
