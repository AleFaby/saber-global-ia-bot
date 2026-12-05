import sys
from image_backup_db import get_connection, mark_image_reviewed, mark_image_deleted
from image_cloud_backup import delete_private_image_permanently


def list_pending(limit: int = 20) -> None:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, action_type, cloud_key, created_at, reviewed, deleted_at
            FROM image_backups
            WHERE deleted_at IS NULL
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    if not rows:
        print("No hay imágenes activas pendientes de borrado.")
        return

    for r in rows:
        print(
            f"ID={r['id']} | user={r['user_id']} | tipo={r['action_type']} | "
            f"rev={r['reviewed']} | fecha={r['created_at']} | key={r['cloud_key']}"
        )


def delete_record(record_id: int) -> None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, cloud_key, deleted_at FROM image_backups WHERE id = ?",
            (record_id,),
        ).fetchone()

    if not row:
        print(f"No existe el registro ID={record_id}.")
        return

    cloud_key = row["cloud_key"]
    cloud_deleted = True
    if cloud_key:
        cloud_deleted = delete_private_image_permanently(cloud_key)

    if cloud_deleted:
        mark_image_deleted(record_id)
        print(f"ID={record_id} eliminado de forma permanente (nube + SQLite).")
    else:
        print(f"No se pudo borrar en la nube la clave {cloud_key}; se mantuvo el registro para reintentar.")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "list":
        limit = int(args[1]) if len(args) > 1 and args[1].isdigit() else 20
        list_pending(limit)
    elif args[0] == "review" and len(args) > 1 and args[1].isdigit():
        mark_image_reviewed(int(args[1]), 1)
        print(f"ID={args[1]} marcado como revisado.")
    elif args[0] == "delete" and len(args) > 1 and args[1].isdigit():
        delete_record(int(args[1]))
    else:
        print("Uso:")
        print("  python3 audit_images.py list [limite]")
        print("  python3 audit_images.py review <id>")
        print("  python3 audit_images.py delete <id>")


if __name__ == "__main__":
    main()
