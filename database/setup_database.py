#!/usr/bin/env python3
"""
Database setup script for FFXI AH Scraper

Usage:
    python setup_database.py --create     # Create tables
    python setup_database.py --drop       # Drop all tables (WARNING!)
    python setup_database.py --reset      # Drop and recreate
    python setup_database.py --sql        # Run SQL schema file
"""

import argparse
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import psycopg2
from loguru import logger

from ffxi_ah_scraper.database import DatabaseManager


def run_sql_file(database_url: str, sql_file: Path):
    """
    Run SQL file directly using psycopg2

    Args:
        database_url: PostgreSQL connection string
        sql_file: Path to SQL file
    """
    logger.info(f"Running SQL file: {sql_file}")

    # Parse database URL
    # Format: postgresql://user:password@host:port/database
    url_parts = database_url.replace("postgresql://", "").split("@")
    if len(url_parts) != 2:
        logger.error("Invalid database URL format")
        return

    user_pass = url_parts[0].split(":")
    host_db = url_parts[1].split("/")

    if len(user_pass) == 2:
        user, password = user_pass
    else:
        user = user_pass[0]
        password = None

    if ":" in host_db[0]:
        host, port = host_db[0].split(":")
    else:
        host = host_db[0]
        port = "5432"

    database = host_db[1] if len(host_db) > 1 else "ffxi_scraper"

    # Connect and run SQL
    try:
        conn_params = {
            "host": host,
            "port": port,
            "database": database,
            "user": user,
        }
        if password:
            conn_params["password"] = password

        conn = psycopg2.connect(**conn_params)
        conn.autocommit = True

        with open(sql_file, "r") as f:
            sql = f.read()

        cursor = conn.cursor()
        cursor.execute(sql)

        logger.success("SQL file executed successfully")

        cursor.close()
        conn.close()

    except Exception as e:
        logger.error(f"Failed to run SQL file: {str(e)}")
        raise


def create_database_if_not_exists(database_url: str):
    """
    Create the database if it doesn't exist

    Args:
        database_url: PostgreSQL connection string
    """
    # Parse URL to get database name
    url_parts = database_url.replace("postgresql://", "").split("@")
    if len(url_parts) != 2:
        return

    host_db = url_parts[1].split("/")
    database_name = host_db[1] if len(host_db) > 1 else "ffxi_scraper"

    # Parse connection info
    user_pass = url_parts[0].split(":")
    host_port = host_db[0].split(":")

    user = user_pass[0]
    password = user_pass[1] if len(user_pass) > 1 else None
    host = host_port[0]
    port = host_port[1] if len(host_port) > 1 else "5432"

    try:
        # Connect to postgres database to create our database
        conn_params = {
            "host": host,
            "port": port,
            "database": "postgres",
            "user": user,
        }
        if password:
            conn_params["password"] = password

        conn = psycopg2.connect(**conn_params)
        conn.autocommit = True
        cursor = conn.cursor()

        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (database_name,)
        )
        exists = cursor.fetchone()

        if not exists:
            logger.info(f"Creating database: {database_name}")
            cursor.execute(f'CREATE DATABASE "{database_name}"')
            logger.success(f"Database '{database_name}' created")
        else:
            logger.info(f"Database '{database_name}' already exists")

        cursor.close()
        conn.close()

    except Exception as e:
        logger.warning(f"Could not create database: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="Setup FFXI AH Scraper database")
    parser.add_argument(
        "--create", action="store_true", help="Create tables using SQLAlchemy"
    )
    parser.add_argument(
        "--drop", action="store_true", help="Drop all tables (WARNING: deletes data!)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop and recreate all tables (WARNING: deletes data!)",
    )
    parser.add_argument("--sql", action="store_true", help="Run SQL schema file")
    parser.add_argument(
        "--url",
        type=str,
        default=os.getenv("DATABASE_URL", "postgresql://localhost:5432/ffxi_scraper"),
        help="Database URL (default: postgresql://localhost:5432/ffxi_scraper)",
    )

    args = parser.parse_args()

    # If no action specified, show help
    if not (args.create or args.drop or args.reset or args.sql):
        parser.print_help()
        return

    logger.info("=" * 70)
    logger.info("FFXI AH Scraper - Database Setup")
    logger.info("=" * 70)

    # Ensure database exists
    create_database_if_not_exists(args.url)

    # Initialize database manager
    db_manager = DatabaseManager(database_url=args.url)
    db_manager.init_engine()

    try:
        if args.drop or args.reset:
            confirm = input(
                "⚠️  WARNING: This will DELETE ALL DATA. Are you sure? (yes/no): "
            )
            if confirm.lower() == "yes":
                db_manager.drop_tables()
                logger.success("Tables dropped")
            else:
                logger.info("Operation cancelled")
                return

        if args.create or args.reset:
            db_manager.create_tables()
            logger.success("Tables created")

        if args.sql:
            sql_file = Path(__file__).parent / "schema.sql"
            if sql_file.exists():
                run_sql_file(args.url, sql_file)
            else:
                logger.error(f"SQL file not found: {sql_file}")

        logger.info("=" * 70)
        logger.success("Database setup complete!")
        logger.info("=" * 70)

    finally:
        db_manager.close()


if __name__ == "__main__":
    main()
