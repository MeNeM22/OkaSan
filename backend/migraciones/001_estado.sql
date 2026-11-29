-- Estado completo del hogar en Supabase.
-- Una sola fila: la app guarda heladera, freezer y tareas juntos, igual que en
-- datos.json. No se crea acceso anónimo: solo la app, con su cadena de
-- conexión, puede leer y escribir.

create table if not exists estado (
  id int primary key check (id = 1),
  datos jsonb not null,
  version bigint not null default 1,
  actualizado_en timestamptz not null default now()
);

alter table estado enable row level security;
