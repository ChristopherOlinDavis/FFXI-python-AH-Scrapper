"""Utility to compare data from multiple wiki sources"""

from typing import Dict, List, Any
from loguru import logger


class WikiComparator:
    """Compare and analyze differences between wiki sources"""

    def __init__(self):
        """Initialize the comparator"""
        self.differences = []

    def compare_acquisition_data(
        self, bg_wiki_data: Dict[str, Any], ffxiclopedia_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Compare acquisition data from BG Wiki and FFXIclopedia

        Args:
            bg_wiki_data: Data extracted from BG Wiki
            ffxiclopedia_data: Data extracted from FFXIclopedia

        Returns:
            Comparison report with differences and merged data
        """
        comparison = {
            "sources_compared": ["bg_wiki", "ffxiclopedia"],
            "differences_found": [],
            "merged_data": {},
            "confidence": "high",  # high/medium/low based on agreement
        }

        # Compare each acquisition method
        self._compare_obtained_from(
            bg_wiki_data.get("obtained_from", []),
            ffxiclopedia_data.get("obtained_from", []),
            comparison,
        )

        self._compare_crafting(
            bg_wiki_data.get("crafted_from", {}),
            ffxiclopedia_data.get("crafted_from", {}),
            comparison,
        )

        self._compare_vendors(
            bg_wiki_data.get("purchased_from", []),
            ffxiclopedia_data.get("purchased_from", []),
            comparison,
        )

        self._compare_drops(
            bg_wiki_data.get("dropped_by", []),
            ffxiclopedia_data.get("dropped_by", []),
            comparison,
        )

        self._compare_quests(
            bg_wiki_data.get("quest_reward", []),
            ffxiclopedia_data.get("quest_reward", []),
            comparison,
        )

        # Merge the data intelligently
        comparison["merged_data"] = self._merge_data(bg_wiki_data, ffxiclopedia_data)

        # Calculate confidence based on agreement
        num_differences = len(comparison["differences_found"])
        if num_differences == 0:
            comparison["confidence"] = "high"
        elif num_differences <= 3:
            comparison["confidence"] = "medium"
        else:
            comparison["confidence"] = "low"

        # Log the comparison results
        self._log_comparison(comparison)

        return comparison

    def _compare_obtained_from(
        self, bg_data: List[str], ffxi_data: List[str], comparison: Dict
    ):
        """Compare general obtainment methods"""
        bg_set = set(method.lower() for method in bg_data)
        ffxi_set = set(method.lower() for method in ffxi_data)

        # Find differences
        only_in_bg = bg_set - ffxi_set
        only_in_ffxi = ffxi_set - bg_set

        if only_in_bg:
            comparison["differences_found"].append(
                {
                    "field": "obtained_from",
                    "type": "missing_in_ffxiclopedia",
                    "values": list(only_in_bg),
                }
            )

        if only_in_ffxi:
            comparison["differences_found"].append(
                {
                    "field": "obtained_from",
                    "type": "missing_in_bg_wiki",
                    "values": list(only_in_ffxi),
                }
            )

    def _compare_crafting(
        self, bg_data: Dict[str, Any], ffxi_data: Dict[str, Any], comparison: Dict
    ):
        """Compare crafting recipe data"""
        if bg_data.get("is_craftable") != ffxi_data.get("is_craftable"):
            comparison["differences_found"].append(
                {
                    "field": "is_craftable",
                    "bg_wiki": bg_data.get("is_craftable"),
                    "ffxiclopedia": ffxi_data.get("is_craftable"),
                }
            )

        if bg_data.get("craft_type") != ffxi_data.get("craft_type"):
            comparison["differences_found"].append(
                {
                    "field": "craft_type",
                    "bg_wiki": bg_data.get("craft_type"),
                    "ffxiclopedia": ffxi_data.get("craft_type"),
                }
            )

        # Compare materials
        bg_materials = set(bg_data.get("materials", []))
        ffxi_materials = set(ffxi_data.get("materials", []))

        if bg_materials != ffxi_materials:
            comparison["differences_found"].append(
                {
                    "field": "crafting_materials",
                    "only_in_bg_wiki": list(bg_materials - ffxi_materials),
                    "only_in_ffxiclopedia": list(ffxi_materials - bg_materials),
                }
            )

    def _compare_vendors(
        self, bg_data: List[Dict], ffxi_data: List[Dict], comparison: Dict
    ):
        """Compare NPC vendor data"""
        # Extract vendor names for comparison
        bg_vendors = set()
        ffxi_vendors = set()

        for vendor in bg_data:
            if "npc_name" in vendor:
                bg_vendors.add(vendor["npc_name"].lower())
            elif "info" in vendor:
                bg_vendors.add(vendor["info"].lower())

        for vendor in ffxi_data:
            if "npc_name" in vendor:
                ffxi_vendors.add(vendor["npc_name"].lower())
            elif "info" in vendor:
                ffxi_vendors.add(vendor["info"].lower())

        only_in_bg = bg_vendors - ffxi_vendors
        only_in_ffxi = ffxi_vendors - bg_vendors

        if only_in_bg or only_in_ffxi:
            comparison["differences_found"].append(
                {
                    "field": "vendors",
                    "only_in_bg_wiki": list(only_in_bg),
                    "only_in_ffxiclopedia": list(only_in_ffxi),
                }
            )

    def _compare_drops(
        self, bg_data: List[Dict], ffxi_data: List[Dict], comparison: Dict
    ):
        """Compare monster drop data"""
        bg_monsters = set()
        ffxi_monsters = set()

        for drop in bg_data:
            if "monster" in drop:
                bg_monsters.add(drop["monster"].lower())
            elif "info" in drop:
                # Extract monster name from info text
                bg_monsters.add(drop["info"].lower())

        for drop in ffxi_data:
            if "monster" in drop:
                ffxi_monsters.add(drop["monster"].lower())
            elif "info" in drop:
                ffxi_monsters.add(drop["info"].lower())

        only_in_bg = bg_monsters - ffxi_monsters
        only_in_ffxi = ffxi_monsters - bg_monsters

        if only_in_bg or only_in_ffxi:
            comparison["differences_found"].append(
                {
                    "field": "drop_sources",
                    "only_in_bg_wiki": list(only_in_bg),
                    "only_in_ffxiclopedia": list(only_in_ffxi),
                }
            )

    def _compare_quests(
        self, bg_data: List[Dict], ffxi_data: List[Dict], comparison: Dict
    ):
        """Compare quest reward data"""
        bg_quests = set(q.get("quest_name", "").lower() for q in bg_data)
        ffxi_quests = set(q.get("quest_name", "").lower() for q in ffxi_data)

        only_in_bg = bg_quests - ffxi_quests
        only_in_ffxi = ffxi_quests - bg_quests

        if only_in_bg or only_in_ffxi:
            comparison["differences_found"].append(
                {
                    "field": "quest_rewards",
                    "only_in_bg_wiki": list(only_in_bg),
                    "only_in_ffxiclopedia": list(only_in_ffxi),
                }
            )

    def _merge_data(
        self, bg_wiki_data: Dict[str, Any], ffxiclopedia_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Merge data from both sources intelligently

        Prioritizes BG Wiki where there's disagreement,
        but includes unique info from both sources
        """
        merged = {
            "obtained_from": [],
            "crafted_from": {},
            "purchased_from": [],
            "dropped_by": [],
            "quest_reward": [],
        }

        # Merge obtained_from (combine both)
        merged["obtained_from"] = list(
            set(bg_wiki_data.get("obtained_from", []))
            | set(ffxiclopedia_data.get("obtained_from", []))
        )

        # Merge crafting (prefer BG Wiki if craftable in either)
        if bg_wiki_data.get("crafted_from", {}).get("is_craftable"):
            merged["crafted_from"] = bg_wiki_data.get("crafted_from", {})
        elif ffxiclopedia_data.get("crafted_from", {}).get("is_craftable"):
            merged["crafted_from"] = ffxiclopedia_data.get("crafted_from", {})

        # Merge vendors (combine both)
        merged["purchased_from"] = (
            bg_wiki_data.get("purchased_from", [])
            + ffxiclopedia_data.get("purchased_from", [])
        )

        # Merge drops (combine both)
        merged["dropped_by"] = (
            bg_wiki_data.get("dropped_by", [])
            + ffxiclopedia_data.get("dropped_by", [])
        )

        # Merge quests (combine both)
        merged["quest_reward"] = (
            bg_wiki_data.get("quest_reward", [])
            + ffxiclopedia_data.get("quest_reward", [])
        )

        return merged

    def _log_comparison(self, comparison: Dict[str, Any]):
        """Log the comparison results"""
        num_diffs = len(comparison["differences_found"])

        if num_diffs == 0:
            logger.success(
                "Wiki data comparison: Perfect match! No differences found."
            )
        else:
            logger.warning(
                f"Wiki data comparison: Found {num_diffs} difference(s) "
                f"(Confidence: {comparison['confidence']})"
            )

            for diff in comparison["differences_found"]:
                logger.info(f"  - Difference in field: {diff['field']}")
                if "only_in_bg_wiki" in diff and diff["only_in_bg_wiki"]:
                    logger.info(f"    Only in BG Wiki: {diff['only_in_bg_wiki']}")
                if "only_in_ffxiclopedia" in diff and diff["only_in_ffxiclopedia"]:
                    logger.info(
                        f"    Only in FFXIclopedia: {diff['only_in_ffxiclopedia']}"
                    )

    def generate_comparison_report(self, comparison: Dict[str, Any]) -> str:
        """
        Generate a human-readable comparison report

        Args:
            comparison: Comparison data

        Returns:
            Formatted report string
        """
        report_lines = [
            "=" * 60,
            "WIKI COMPARISON REPORT",
            "=" * 60,
            f"Sources: {', '.join(comparison['sources_compared'])}",
            f"Confidence Level: {comparison['confidence'].upper()}",
            f"Differences Found: {len(comparison['differences_found'])}",
            "",
        ]

        if comparison["differences_found"]:
            report_lines.append("DIFFERENCES:")
            report_lines.append("-" * 60)

            for i, diff in enumerate(comparison["differences_found"], 1):
                report_lines.append(f"{i}. Field: {diff['field']}")

                if "only_in_bg_wiki" in diff and diff["only_in_bg_wiki"]:
                    report_lines.append(
                        f"   Only in BG Wiki: {', '.join(map(str, diff['only_in_bg_wiki']))}"
                    )

                if "only_in_ffxiclopedia" in diff and diff["only_in_ffxiclopedia"]:
                    report_lines.append(
                        f"   Only in FFXIclopedia: {', '.join(map(str, diff['only_in_ffxiclopedia']))}"
                    )

                if "bg_wiki" in diff and "ffxiclopedia" in diff:
                    report_lines.append(f"   BG Wiki: {diff['bg_wiki']}")
                    report_lines.append(f"   FFXIclopedia: {diff['ffxiclopedia']}")

                report_lines.append("")

        report_lines.append("=" * 60)

        return "\n".join(report_lines)
