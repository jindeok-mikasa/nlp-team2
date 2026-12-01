-- Supabase > SQL Editor 에 붙여넣고 Run (2번 담당)
-- 최근 읽은 뉴스 기록 (로그인 후 저장)
create table if not exists read_history (
  id bigint generated always as identity primary key,
  user_email text not null,
  article_url text not null,          -- 본문 직접 붙여넣기는 'pasted:<해시>' 형태로 저장
  title text,
  read_at timestamptz default now(),
  unique (user_email, article_url)    -- 같은 기사를 다시 읽으면 read_at만 갱신
);
