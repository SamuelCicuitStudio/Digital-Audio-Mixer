// SPDX-License-Identifier: MIT
#include "computer_audio.h"

enum computer_permission computer_admit(const struct plan *plan, const struct computer_evidence *e)
{
    if (!plan || !e || !e->qualified || !e->fresh || !plan->computer_attach ||
        !e->mixer_ready || (e->channels != 2 && e->channels != 12) ||
        !betty_grant_matches(plan, e->core, e->limited) ||
        e->ac != !!(e->core & LOCAL_AC))
        return COMPUTER_DENY;

    if (e->configuration_matches && plan->mode == COMPUTER_AUDIO &&
        (e->core & UAC_DEVICE) && e->transport_requested)
        return COMPUTER_STREAM;
    return COMPUTER_ENUMERATE;
}
