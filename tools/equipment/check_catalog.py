"""Check the v1 workbench's client catalog, SQL seed, and wild encounter sources."""
import json
import re
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "Assets/Resources/Equipment/Catalog.json"
MIGRATION = ROOT / "Supabase/migrations/20261126183715_player_equipment_workbench.sql"
CRAFTING_UPDATE = ROOT / "Supabase/migrations/20261129235739_equipment_luminarian_and_crafting_effects.sql"
MANIFEST = ROOT / "backend/Chainbound.BattleService/manifests/gameplay-manifest.json"


def check_equal(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label} differs. Found {actual!r}, expected {expected!r}")


def seed_rows(connection, migration, table, follow_up=""):
    # The frozen v1 seed contains ordinary VALUES lists. SQLite handles the SQL
    # quoting, including apostrophes in display names and JSON recipe costs.
    match = re.search(rf"INSERT INTO public\.{table}\(([^)]+)\) VALUES\s+[^;]+;", migration)
    if match is None:
        raise ValueError(f"Missing seed for {table}")
    connection.execute(f"CREATE TABLE {table} ({match.group(1)})")
    connection.execute(match.group().replace("public.", "", 1))
    for statement in re.findall(rf"(?:INSERT INTO public\.{table}\(|UPDATE public\.{table} SET )[^;]+;", follow_up):
        connection.execute(statement.replace("public.", "", 1))
    return list(connection.execute(f"SELECT * FROM {table}"))


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    migration = MIGRATION.read_text(encoding="utf-8")
    crafting_update = CRAFTING_UPDATE.read_text(encoding="utf-8")
    grades = [grade["id"] for grade in catalog["grades"]]
    bills = {bill["rarity"]: bill for bill in catalog["bills"]}
    sources = {(species, family["id"]) for family in catalog["families"] for species in family["species"]}
    wild = {target["speciesId"] for entry in manifest["encounters"] if entry["battleKind"] == 0
            for target in entry["targets"]}
    check_equal("Unmapped wild species", wild - {species for species, _ in sources}, set())
    recipes = {recipe["definition_id"]: recipe for recipe in catalog["recipes"]}
    for slot in ("head", "body"):
        check_equal(f"{slot} recipes", sum(recipe["slot"] == slot for recipe in recipes.values()), 10)

    with sqlite3.connect(":memory:") as db:
        check_equal("Effect ranges", set(seed_rows(db, migration, "equipment_effects", crafting_update)),
                    {(e["id"], e["min"], e["max"], e["cap"]) for e in catalog["effects"]})
        check_equal("Drop rates", set(seed_rows(db, migration, "equipment_grades")),
                    {(g["id"], g["chance_bps"]) for g in catalog["grades"]})
        check_equal("Modifier pools", set(seed_rows(db, migration, "equipment_pools")),
                    {(p["id"], effect) for p in catalog["pools"] for effect in p["effects"]})
        check_equal("Species and materials", set(seed_rows(db, migration, "equipment_species_materials")), sources)
        definitions = seed_rows(db, migration, "equipment_definitions", crafting_update)
        check_equal("Recipe IDs", {row[0] for row in definitions}, set(recipes))
        for item, name, slot, rarity, primary, secondary, first, second, cost in definitions:
            recipe = recipes[item]
            check_equal(item, [name, slot, rarity, primary, secondary, first, second],
                        [recipe["name"], recipe["slot"], recipe["rarity"], recipe["primary"],
                         recipe["secondary"], *recipe["effects"]])
            expected_cost = [
                {"affinity": recipe[family], "grade": grade, "quantity": quantity}
                for family in ("primary", "secondary")
                for grade, quantity in zip(grades, bills[rarity][family]) if quantity
            ]
            check_equal(f"{item} cost", json.loads(cost), expected_cost)

    print(f"Matched {len(recipes)} recipes and all {len(wild)} wild species across the client and database seed.")


if __name__ == "__main__":
    main()
