import argparse
import asyncio
from getpass import getpass
from uuid import uuid4

from master_booksy.adapters.database.connection import AsyncSessionFactory
from master_booksy.adapters.repositories.user_repository import UserRepository
from master_booksy.adapters.security import hash_password
from master_booksy.domain.entities.user import User
from master_booksy.domain.enums.user_role import UserRole


async def create_admin() -> None:
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password: ")

    if len(password) < 8:
        print("Password must contain at least 8 characters.")
        return

    async with AsyncSessionFactory() as session:
        repository = UserRepository(session)

        if await repository.exists_by_email(email):
            print("A user with this email already exists.")
            return

        admin = User(
            id=uuid4(),
            email=email,
            password_hash=hash_password(password),
            role=UserRole.ADMIN,
        )

        await repository.create(admin)
        await session.commit()

    print(f"Admin account created: {email}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="master-booksy",
        description="ARUN Beauty Studio CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("create-admin")

    args = parser.parse_args()

    if args.command == "create-admin":
        asyncio.run(create_admin())


if __name__ == "__main__":
    main()
