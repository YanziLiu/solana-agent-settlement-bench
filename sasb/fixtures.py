"""Execute single-transfer controls in LiteSVM. No RPC, wallet files or real tokens."""

from solders.keypair import Keypair
from solders.litesvm import LiteSVM
from solders.system_program import CreateAccountParams, create_account
from solders.token.state import TokenAccount
from solders.transaction import Transaction
from solders.transaction_metadata import FailedTransactionMetadata
from spl.token.constants import MINT_LEN, TOKEN_PROGRAM_ID
from spl.token.instructions import (
    create_associated_token_account,
    get_associated_token_address,
    initialize_mint,
    mint_to,
    transfer_checked,
)
from spl.token.models import InitializeMintParams, MintToParams, TransferCheckedParams


def execute(kind, due):
    """Return normalized, transaction-local observations. Aliases are scoped to one order."""
    if kind == "unseen":
        return None
    vm = LiteSVM()
    sponsor, buyer, seller, other, usd, alt = [Keypair() for _ in range(6)]
    mint = alt if kind == "asset" else usd
    owner = other if kind == "recipient" else seller
    payer, asset = sponsor.pubkey(), mint.pubkey()
    vm.airdrop(payer, 1_000_000_000)

    def send(ixs, signer):
        return vm.send_transaction(
            Transaction.new_signed_with_payer(
                ixs, payer, [sponsor, signer], vm.latest_blockhash()
            )
        )

    source = get_associated_token_address(buyer.pubkey(), asset)
    target = get_associated_token_address(owner.pubkey(), asset)
    amount = due - 1 if kind == "short" else due
    provision = amount - 1 if kind == "failure" else due + 100
    setup = [
        create_account(
            CreateAccountParams(
                from_pubkey=payer,
                to_pubkey=asset,
                space=MINT_LEN,
                lamports=vm.minimum_balance_for_rent_exemption(MINT_LEN),
                owner=TOKEN_PROGRAM_ID,
            )
        ),
        initialize_mint(
            InitializeMintParams(
                program_id=TOKEN_PROGRAM_ID,
                mint=asset,
                decimals=6,
                mint_authority=payer,
            )
        ),
        create_associated_token_account(payer, buyer.pubkey(), asset),
        create_associated_token_account(payer, owner.pubkey(), asset),
        mint_to(
            MintToParams(
                program_id=TOKEN_PROGRAM_ID,
                mint=asset,
                dest=source,
                mint_authority=payer,
                amount=provision,
            )
        ),
    ]
    prepared = send(setup, mint)
    if isinstance(prepared, FailedTransactionMetadata):
        raise RuntimeError(str(prepared))

    def account(addr):
        return TokenAccount.from_bytes(vm.get_account(addr).data)

    pre = account(target)
    lamports = vm.get_balance(payer)
    result = send(
        [
            transfer_checked(
                TransferCheckedParams(
                    program_id=TOKEN_PROGRAM_ID,
                    source=source,
                    dest=target,
                    mint=asset,
                    owner=buyer.pubkey(),
                    amount=amount,
                    decimals=6,
                )
            )
        ],
        buyer,
    )
    failed = isinstance(result, FailedTransactionMetadata)
    post = account(target)
    fee = lamports - vm.get_balance(payer)
    if (
        failed != (kind == "failure")
        or fee <= 0
        or post.amount - pre.amount != (0 if failed else amount)
    ):
        raise RuntimeError(f"Unexpected SPL outcome: {kind} {result}")
    return dict(
        err="instruction_error" if failed else None,
        fee_payer="sponsor",
        fee_lamports=fee,
        recipient="store" if post.owner == seller.pubkey() else "other",
        mint="USD_TEST" if post.mint == usd.pubkey() else "ALT_TEST",
        pre=pre.amount,
        post=post.amount,
    )
