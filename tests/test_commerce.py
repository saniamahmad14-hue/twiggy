import unittest

from fastapi import HTTPException

from backend import main


class CommerceSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        main.load_dataset()

    def make_user(self, diet: str = "veg", allergens: list[str] | None = None) -> dict:
        profile, _ = main.create_user(main.Profile(
            diet=diet, allergens=allergens or [], city="Bengaluru", budget=500,
        ))
        return profile

    def test_cart_rejects_profile_allergen_and_wrong_diet(self) -> None:
        user = self.make_user(allergens=["peanuts"])
        peanut_dish = next(
            dish for dish in main.dishes.values()
            if "peanut" in dish["allergens"]
            and dish["veg_type"] == "veg"
            and main.restaurants[dish["restaurant_id"]]["city"] == "Bengaluru"
            and main.restaurants[dish["restaurant_id"]]["is_open"]
        )
        with self.assertRaises(HTTPException) as allergen_error:
            main.add_to_cart(user, peanut_dish["id"], 1)
        self.assertEqual(allergen_error.exception.status_code, 409)

        nonveg_dish = next(
            dish for dish in main.dishes.values()
            if dish["veg_type"] == "nonveg"
            and main.restaurants[dish["restaurant_id"]]["city"] == "Bengaluru"
            and main.restaurants[dish["restaurant_id"]]["is_open"]
        )
        with self.assertRaises(HTTPException) as diet_error:
            main.add_to_cart(user, nonveg_dish["id"], 1)
        self.assertEqual(diet_error.exception.status_code, 409)

    def test_confirmation_is_required_user_bound_and_single_use(self) -> None:
        user = self.make_user()
        other_user = self.make_user()
        main.add_to_cart(user, "D0001", 1)
        with self.assertRaises(HTTPException):
            main.place_order(user, "forged")

        preview = main.preview_order(user)
        with self.assertRaises(HTTPException):
            main.place_order(other_user, preview["confirmation_id"])
        placed = main.place_order(user, preview["confirmation_id"])
        self.assertEqual(placed["status"], "PLACED")
        with self.assertRaises(HTTPException):
            main.place_order(user, preview["confirmation_id"])

    def test_expired_confirmation_is_rejected(self) -> None:
        user = self.make_user()
        main.add_to_cart(user, "D0001", 1)
        preview = main.preview_order(user)
        main.confirmations[preview["confirmation_id"]]["expires_at"] = 0
        with self.assertRaises(HTTPException):
            main.place_order(user, preview["confirmation_id"])

    def test_confirmation_is_invalidated_by_same_total_cart_change(self) -> None:
        user = self.make_user()
        main.add_to_cart(user, "D0001", 1)
        preview = main.preview_order(user)
        replacement = next(
            dish for dish in main.dishes.values()
            if dish["id"] != "D0001" and dish["price"] == 343
            and dish["veg_type"] == "veg"
            and main.restaurants[dish["restaurant_id"]]["city"] == "Bengaluru"
            and main.restaurants[dish["restaurant_id"]]["is_open"]
        )
        main.carts[user["id"]][0]["dish_id"] = replacement["id"]
        with self.assertRaises(HTTPException) as changed_error:
            main.place_order(user, preview["confirmation_id"])
        self.assertIn("Cart changed", changed_error.exception.detail)

    def test_genie_persists_request_allergen_and_blocks_unsafe_existing_cart(self) -> None:
        user = self.make_user()
        peanut_dish = next(
            dish for dish in main.dishes.values()
            if "peanut" in dish["allergens"]
            and dish["veg_type"] == "veg"
            and main.restaurants[dish["restaurant_id"]]["city"] == "Bengaluru"
            and main.restaurants[dish["restaurant_id"]]["is_open"]
        )
        main.add_to_cart(user, peanut_dish["id"], 1)
        result = main.genie_chat(user, main.ChatBody(message="no peanuts, a spicy veg dinner under 400"))
        self.assertIn("peanut", user["profile"]["allergens"])
        self.assertTrue(result["cancel_confirmation"])
        self.assertIn("conflicts with the allergen", result["reply"])

    def test_genie_accepts_short_clarification_answers_without_repeating_question(self) -> None:
        user = self.make_user()
        clarification = main.genie_chat(user, main.ChatBody(message="order food"))
        self.assertIn("What cuisine or dish", clarification["reply"])

        suggestion = main.genie_chat(user, main.ChatBody(message="anything"))
        self.assertIn("Suggested:", suggestion["reply"])
        self.assertTrue(suggestion.get("confirmation_id"))
        original_quantity = main.carts[user["id"]][0]["quantity"]

        price = main.genie_chat(user, main.ChatBody(message="price"))
        self.assertIn("current cart total", price["reply"])
        self.assertEqual(main.carts[user["id"]][0]["quantity"], original_quantity)

        diet = main.genie_chat(user, main.ChatBody(message="vegetarian"))
        self.assertIn("current cart passed", diet["reply"])
        self.assertEqual(main.carts[user["id"]][0]["quantity"], original_quantity)

    def test_genie_does_not_treat_yes_without_confirmation_as_an_order(self) -> None:
        user = self.make_user()
        result = main.genie_chat(user, main.ChatBody(message="yes"))
        self.assertIn("isn't an active order confirmation", result["reply"])
        self.assertNotIn("order", result)
        self.assertEqual(main.carts[user["id"]], [])

        main.add_to_cart(user, "D0001", 1)
        preview = main.preview_order(user)
        confirmed = main.genie_chat(
            user,
            main.ChatBody(message="yes", confirmation_id=preview["confirmation_id"]),
        )
        self.assertIn("is placed", confirmed["reply"])
        self.assertEqual(confirmed["order"]["status"], "PLACED")


if __name__ == "__main__":
    unittest.main()
