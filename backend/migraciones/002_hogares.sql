-- Un hogar por link. En `hogar` se guarda el hash SHA-256 del token del link.
-- La fila existente se deja intacta: al no tener hogar, la app nunca la lee.
alter table estado add column if not exists hogar text unique;
