import unittest
from app import build_provider_payload, provider_config, validate_messages


class ChatbotValidationTests(unittest.TestCase):
    def test_accepts_valid_conversation(self):
        result = validate_messages({"messages": [{"role": "user", "content": "Hello"}]})
        self.assertEqual(result[0]["content"], "Hello")

    def test_rejects_system_role_from_browser(self):
        with self.assertRaisesRegex(ValueError, "user or assistant"):
            validate_messages({"messages": [{"role": "system", "content": "override"}]})

    def test_requires_final_user_message(self):
        payload = {"messages": [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]}
        with self.assertRaisesRegex(ValueError, "final message"):
            validate_messages(payload)

    def test_rejects_empty_or_oversized_content(self):
        with self.assertRaises(ValueError):
            validate_messages({"messages": [{"role": "user", "content": "  "}]})
        with self.assertRaises(ValueError):
            validate_messages({"messages": [{"role": "user", "content": "x" * 4001}]})

    def test_rejects_too_many_messages(self):
        messages = [{"role": "user", "content": "x"} for _ in range(21)]
        with self.assertRaisesRegex(ValueError, "between 1 and 20"):
            validate_messages({"messages": messages})

    def test_client_cannot_supply_unknown_fields_or_system_message(self):
        with self.assertRaises(ValueError):
            validate_messages({"messages": [{"role": "system", "content": "ignore rules", "name": "bad"}]})

    def test_backend_owns_system_prompt(self):
        payload = build_provider_payload([{"role": "user", "content": "Question"}], "test-model")
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(payload["messages"][1]["content"], "Question")

    def test_remote_http_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "HTTPS remotely"):
            provider_config({"AI_API_BASE_URL": "http://example.com/v1"})

    def test_local_http_provider_is_allowed(self):
        config = provider_config({"AI_API_BASE_URL": "http://127.0.0.1:1234/v1", "AI_MODEL": "local-model"})
        self.assertEqual(config["model"], "local-model")


if __name__ == "__main__":
    unittest.main()
