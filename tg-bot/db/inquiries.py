import aiosqlite


async def save_inquiry(
    db: aiosqlite.Connection,
    source: str,
    client_name: str,
    request_text: str,
    items_json: str,
    kp_path: str | None,
) -> int:
    async with db.execute(
        """
        INSERT INTO inquiries (source, client_name, request_text, items_json, kp_path)
        VALUES (?, ?, ?, ?, ?)
        """,
        (source, client_name, request_text, items_json, kp_path),
    ) as cur:
        await db.commit()
        return cur.lastrowid


async def update_inquiry_status(
    db: aiosqlite.Connection,
    inquiry_id: int,
    status: str,
    sent_at: str | None = None,
) -> None:
    await db.execute(
        "UPDATE inquiries SET status=?, sent_at=? WHERE id=?",
        (status, sent_at, inquiry_id),
    )
    await db.commit()


async def get_inquiries_since(
    db: aiosqlite.Connection,
    since_iso: str,
) -> list:
    async with db.execute(
        "SELECT * FROM inquiries WHERE created_at >= ?",
        (since_iso,),
    ) as cur:
        return await cur.fetchall()
