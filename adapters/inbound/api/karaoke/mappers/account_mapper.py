from adapters.inbound.api.karaoke.responses.account_responses import (
    SignUpResponse,
    TokenPairResponse,
)


def to_token_pair_response(tokens) -> TokenPairResponse:
    return TokenPairResponse(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


def to_sign_up_response(result) -> SignUpResponse:
    return SignUpResponse(
        participant_id=result.participant.id,
        pseudo=result.participant.pseudo,
        access_token=result.tokens.access_token,
        refresh_token=result.tokens.refresh_token,
    )
