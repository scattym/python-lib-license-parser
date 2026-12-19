import unittest
from license.cardreader import License

class TestLicenseParser(unittest.TestCase):
    def test_license_creation(self):
        # Test that we can create a License object
        license_obj = License()
        self.assertIsNotNone(license_obj)
        
    def test_license_has_fields(self):
        # Test that the license object has fields attribute
        license_obj = License()
        self.assertTrue(hasattr(license_obj, 'fields'))

if __name__ == '__main__':
    unittest.main()