CREATE DATABASE IF NOT EXISTS covid_dashboard
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE covid_dashboard;

-- 基础维度表：洲、国家和国家背景信息，用于页面筛选和多表关联统计。
CREATE TABLE IF NOT EXISTS continents (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(64) NOT NULL UNIQUE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS locations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  iso_code VARCHAR(16) NOT NULL UNIQUE,
  location_name VARCHAR(128) NOT NULL,
  continent_id INT NULL,
  population BIGINT NULL,
  population_density DECIMAL(16,4) NULL,
  median_age DECIMAL(8,3) NULL,
  aged_65_older DECIMAL(8,3) NULL,
  aged_70_older DECIMAL(8,3) NULL,
  gdp_per_capita DECIMAL(16,3) NULL,
  life_expectancy DECIMAL(8,3) NULL,
  human_development_index DECIMAL(8,4) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_locations_continent
    FOREIGN KEY (continent_id) REFERENCES continents(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS country_profile (
  location_id INT PRIMARY KEY,
  extreme_poverty DECIMAL(8,3) NULL,
  cardiovasc_death_rate DECIMAL(12,3) NULL,
  diabetes_prevalence DECIMAL(8,3) NULL,
  female_smokers DECIMAL(8,3) NULL,
  male_smokers DECIMAL(8,3) NULL,
  handwashing_facilities DECIMAL(8,3) NULL,
  hospital_beds_per_thousand DECIMAL(8,3) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_country_profile_location
    FOREIGN KEY (location_id) REFERENCES locations(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 每日事实表：病例、疫苗、医疗检测和政策强度，数据量满足课程要求。
CREATE TABLE IF NOT EXISTS covid_cases_daily (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  location_id INT NOT NULL,
  report_date DATE NOT NULL,
  total_cases BIGINT NULL,
  new_cases DECIMAL(16,3) NULL,
  new_cases_smoothed DECIMAL(16,3) NULL,
  total_deaths BIGINT NULL,
  new_deaths DECIMAL(16,3) NULL,
  new_deaths_smoothed DECIMAL(16,3) NULL,
  total_cases_per_million DECIMAL(16,3) NULL,
  new_cases_per_million DECIMAL(16,3) NULL,
  total_deaths_per_million DECIMAL(16,3) NULL,
  new_deaths_per_million DECIMAL(16,3) NULL,
  reproduction_rate DECIMAL(8,3) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_cases_location_date (location_id, report_date),
  KEY idx_cases_date (report_date),
  KEY idx_cases_total_cases (total_cases),
  CONSTRAINT fk_cases_location
    FOREIGN KEY (location_id) REFERENCES locations(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS vaccination_daily (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  location_id INT NOT NULL,
  report_date DATE NOT NULL,
  total_vaccinations BIGINT NULL,
  people_vaccinated BIGINT NULL,
  people_fully_vaccinated BIGINT NULL,
  total_boosters BIGINT NULL,
  new_vaccinations BIGINT NULL,
  new_vaccinations_smoothed BIGINT NULL,
  total_vaccinations_per_hundred DECIMAL(10,3) NULL,
  people_vaccinated_per_hundred DECIMAL(10,3) NULL,
  people_fully_vaccinated_per_hundred DECIMAL(10,3) NULL,
  total_boosters_per_hundred DECIMAL(10,3) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_vaccination_location_date (location_id, report_date),
  KEY idx_vaccination_date (report_date),
  CONSTRAINT fk_vaccination_location
    FOREIGN KEY (location_id) REFERENCES locations(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS medical_daily (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  location_id INT NOT NULL,
  report_date DATE NOT NULL,
  icu_patients BIGINT NULL,
  icu_patients_per_million DECIMAL(16,3) NULL,
  hosp_patients BIGINT NULL,
  hosp_patients_per_million DECIMAL(16,3) NULL,
  weekly_icu_admissions DECIMAL(16,3) NULL,
  weekly_icu_admissions_per_million DECIMAL(16,3) NULL,
  weekly_hosp_admissions DECIMAL(16,3) NULL,
  weekly_hosp_admissions_per_million DECIMAL(16,3) NULL,
  total_tests BIGINT NULL,
  new_tests BIGINT NULL,
  positive_rate DECIMAL(10,4) NULL,
  tests_per_case DECIMAL(16,3) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_medical_location_date (location_id, report_date),
  KEY idx_medical_date (report_date),
  CONSTRAINT fk_medical_location
    FOREIGN KEY (location_id) REFERENCES locations(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS policy_daily (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  location_id INT NOT NULL,
  report_date DATE NOT NULL,
  stringency_index DECIMAL(8,3) NULL,
  reproduction_rate DECIMAL(8,3) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uk_policy_location_date (location_id, report_date),
  KEY idx_policy_date (report_date),
  CONSTRAINT fk_policy_location
    FOREIGN KEY (location_id) REFERENCES locations(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 数据导入与原始数据备份表，用于说明数据来源和导入过程。
CREATE TABLE IF NOT EXISTS import_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  file_name VARCHAR(255) NOT NULL,
  source_url VARCHAR(500) NULL,
  imported_rows INT NOT NULL DEFAULT 0,
  status VARCHAR(32) NOT NULL,
  message TEXT NULL,
  started_at DATETIME NOT NULL,
  finished_at DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS owid_raw_data (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  iso_code VARCHAR(16) NOT NULL,
  continent VARCHAR(64) NULL,
  location VARCHAR(128) NOT NULL,
  report_date DATE NOT NULL,
  raw_json JSON NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_raw_location_date (iso_code, report_date),
  KEY idx_raw_date (report_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 登录和角色相关表：满足不同角色、不同用户、个人信息展示要求。
CREATE TABLE IF NOT EXISTS roles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  role_code VARCHAR(64) NOT NULL UNIQUE,
  role_name VARCHAR(64) NOT NULL,
  role_desc VARCHAR(255) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(64) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role_id INT NOT NULL,
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_users_role
    FOREIGN KEY (role_id) REFERENCES roles(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS user_profiles (
  user_id INT PRIMARY KEY,
  real_name VARCHAR(64) NOT NULL,
  department VARCHAR(128) NOT NULL,
  region_scope VARCHAR(128) NOT NULL,
  job_title VARCHAR(128) NOT NULL,
  phone VARCHAR(32) NULL,
  email VARCHAR(128) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_user_profiles_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS login_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  username VARCHAR(64) NOT NULL,
  role_code VARCHAR(64) NOT NULL,
  login_ip VARCHAR(64) NULL,
  logged_at DATETIME NOT NULL,
  CONSTRAINT fk_login_logs_user
    FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 默认演示账号：两个角色各 3 个用户，统一密码为 123456。
INSERT INTO roles (role_code, role_name, role_desc)
VALUES
  ('public_health_analyst', '公共卫生分析员', '负责全球疫情、洲际分布和国家风险分析'),
  ('medical_resource_analyst', '医疗资源分析员', '负责疫苗接种、医疗压力和政策强度分析')
ON DUPLICATE KEY UPDATE
  role_name = VALUES(role_name),
  role_desc = VALUES(role_desc);

INSERT INTO users (username, password_hash, role_id, is_active)
SELECT 'ph_admin', 'pbkdf2:sha256:1000000$EsSW0o50$c2f90b4c9d486644a6ce26a1115b2be21493e4d09715233992d5336b771ef3a3', id, 1
FROM roles WHERE role_code = 'public_health_analyst'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id), is_active = 1;

INSERT INTO users (username, password_hash, role_id, is_active)
SELECT 'ph_researcher', 'pbkdf2:sha256:1000000$EsSW0o50$c2f90b4c9d486644a6ce26a1115b2be21493e4d09715233992d5336b771ef3a3', id, 1
FROM roles WHERE role_code = 'public_health_analyst'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id), is_active = 1;

INSERT INTO users (username, password_hash, role_id, is_active)
SELECT 'ph_monitor', 'pbkdf2:sha256:1000000$EsSW0o50$c2f90b4c9d486644a6ce26a1115b2be21493e4d09715233992d5336b771ef3a3', id, 1
FROM roles WHERE role_code = 'public_health_analyst'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id), is_active = 1;

INSERT INTO users (username, password_hash, role_id, is_active)
SELECT 'mr_admin', 'pbkdf2:sha256:1000000$EsSW0o50$c2f90b4c9d486644a6ce26a1115b2be21493e4d09715233992d5336b771ef3a3', id, 1
FROM roles WHERE role_code = 'medical_resource_analyst'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id), is_active = 1;

INSERT INTO users (username, password_hash, role_id, is_active)
SELECT 'mr_resource', 'pbkdf2:sha256:1000000$EsSW0o50$c2f90b4c9d486644a6ce26a1115b2be21493e4d09715233992d5336b771ef3a3', id, 1
FROM roles WHERE role_code = 'medical_resource_analyst'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id), is_active = 1;

INSERT INTO users (username, password_hash, role_id, is_active)
SELECT 'mr_policy', 'pbkdf2:sha256:1000000$EsSW0o50$c2f90b4c9d486644a6ce26a1115b2be21493e4d09715233992d5336b771ef3a3', id, 1
FROM roles WHERE role_code = 'medical_resource_analyst'
ON DUPLICATE KEY UPDATE role_id = VALUES(role_id), is_active = 1;

INSERT INTO user_profiles (user_id, real_name, department, region_scope, job_title, phone, email)
SELECT id, '陈启航', '全球公共卫生监测中心', '全球', '公共卫生数据负责人', '010-10000001', 'ph_admin@example.com'
FROM users WHERE username = 'ph_admin'
ON DUPLICATE KEY UPDATE real_name = VALUES(real_name), department = VALUES(department), region_scope = VALUES(region_scope), job_title = VALUES(job_title);

INSERT INTO user_profiles (user_id, real_name, department, region_scope, job_title, phone, email)
SELECT id, '林若溪', '疫情趋势研究组', '欧洲与北美', '疫情趋势研究员', '010-10000002', 'ph_researcher@example.com'
FROM users WHERE username = 'ph_researcher'
ON DUPLICATE KEY UPDATE real_name = VALUES(real_name), department = VALUES(department), region_scope = VALUES(region_scope), job_title = VALUES(job_title);

INSERT INTO user_profiles (user_id, real_name, department, region_scope, job_title, phone, email)
SELECT id, '周明远', '区域风险监测组', '亚洲与非洲', '区域风险监测员', '010-10000003', 'ph_monitor@example.com'
FROM users WHERE username = 'ph_monitor'
ON DUPLICATE KEY UPDATE real_name = VALUES(real_name), department = VALUES(department), region_scope = VALUES(region_scope), job_title = VALUES(job_title);

INSERT INTO user_profiles (user_id, real_name, department, region_scope, job_title, phone, email)
SELECT id, '王予安', '医疗资源分析中心', '全球', '医疗资源数据负责人', '010-20000001', 'mr_admin@example.com'
FROM users WHERE username = 'mr_admin'
ON DUPLICATE KEY UPDATE real_name = VALUES(real_name), department = VALUES(department), region_scope = VALUES(region_scope), job_title = VALUES(job_title);

INSERT INTO user_profiles (user_id, real_name, department, region_scope, job_title, phone, email)
SELECT id, '赵清宁', '疫苗接种评估组', '南美与亚洲', '疫苗接种分析员', '010-20000002', 'mr_resource@example.com'
FROM users WHERE username = 'mr_resource'
ON DUPLICATE KEY UPDATE real_name = VALUES(real_name), department = VALUES(department), region_scope = VALUES(region_scope), job_title = VALUES(job_title);

INSERT INTO user_profiles (user_id, real_name, department, region_scope, job_title, phone, email)
SELECT id, '许景澄', '政策响应研究组', '欧洲与大洋洲', '政策强度分析员', '010-20000003', 'mr_policy@example.com'
FROM users WHERE username = 'mr_policy'
ON DUPLICATE KEY UPDATE real_name = VALUES(real_name), department = VALUES(department), region_scope = VALUES(region_scope), job_title = VALUES(job_title);
