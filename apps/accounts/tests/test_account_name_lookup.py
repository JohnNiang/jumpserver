from rest_framework.test import APITestCase

from accounts.models import Account
from assets.models import Asset, Platform
from orgs.models import Organization
from orgs.utils import tmp_to_org
from rbac.builtin import BuiltinRole
from users.models import User


class AccountNameLookupTests(APITestCase):
    """Name fallback on GET /api/v1/accounts/accounts/{pk}/ must not 500."""

    def setUp(self):
        self.org = Organization.default()
        self.admin = User.objects.create(username='account-name-lookup-admin')
        self.org.add_member(self.admin, role=BuiltinRole.org_admin)
        self.client.force_authenticate(self.admin)
        self.client.defaults['HTTP_X_JMS_ORG'] = str(self.org.id)
        self.client.defaults['HTTP_ACCEPT'] = 'application/json'

        with tmp_to_org(self.org):
            platform = Platform.objects.create(
                name='Account name lookup platform',
                category='host',
                type='linux',
            )
            self.asset_a = Asset.objects.create(
                name='account-name-lookup-a',
                address='192.0.2.10',
                platform=platform,
            )
            self.asset_b = Asset.objects.create(
                name='account-name-lookup-b',
                address='192.0.2.11',
                platform=platform,
            )
            self.account_a = Account.objects.create(
                name='root', username='root', asset=self.asset_a, secret='secret-a',
            )
            self.account_b = Account.objects.create(
                name='root', username='root', asset=self.asset_b, secret='secret-b',
            )
            self.unique_account = Account.objects.create(
                name='unique-lookup-account',
                username='unique-lookup-account',
                asset=self.asset_a,
                secret='secret-unique',
            )

    def test_ambiguous_name_lookup_returns_not_found(self):
        response = self.client.get('/api/v1/accounts/accounts/root/')
        self.assertEqual(response.status_code, 404, response.content)

    def test_asset_query_disambiguates_name_lookup(self):
        response = self.client.get(
            '/api/v1/accounts/accounts/root/',
            {'asset': str(self.asset_a.id)},
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['id'], str(self.account_a.id))

    def test_unique_name_lookup_returns_account(self):
        response = self.client.get('/api/v1/accounts/accounts/unique-lookup-account/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['id'], str(self.unique_account.id))

    def test_uuid_lookup_returns_account(self):
        response = self.client.get(f'/api/v1/accounts/accounts/{self.account_a.id}/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['id'], str(self.account_a.id))

    def test_unique_asset_name_lookup_still_works(self):
        response = self.client.get('/api/v1/assets/assets/account-name-lookup-a/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['id'], str(self.asset_a.id))

    def test_missing_name_lookup_returns_not_found(self):
        response = self.client.get('/api/v1/accounts/accounts/no-such-account-name/')
        self.assertEqual(response.status_code, 404, response.content)
