-- Supabase > SQL Editor 에 붙여넣고 Run (2번 담당)
create table if not exists vocab (
  id bigint generated always as identity primary key,
  user_email text not null,
  term text not null,
  definition text,
  easy_explanation text,
  example text,
  article_url text,
  article_title text,                 -- 단어장 화면 "출처: 기사 제목 ↗"
  created_at timestamptz default now(),
  unique (user_email, term)
);

-- 이미 예전 버전(article_title 없음)으로 테이블을 만들었다면 아래 한 줄만 실행
-- alter table vocab add column if not exists article_title text;
