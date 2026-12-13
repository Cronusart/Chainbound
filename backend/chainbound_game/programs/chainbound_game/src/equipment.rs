use super::*;
use mpl_core::instructions::{CreateCollectionV2CpiBuilder, UpdatePluginV1CpiBuilder};

#[derive(Accounts)]
pub struct InitializeEquipmentCollection<'info> {
    #[account(seeds = [b"game_config"], bump = config.bump, has_one = program_authority)]
    pub config: Account<'info, GameConfig>,
    #[account(mut)]
    pub program_authority: Signer<'info>,
    /// CHECK: Unique collection created by Core with this program signing.
    #[account(mut, seeds = [b"equipment_collection"], bump)]
    pub collection: UncheckedAccount<'info>,
    /// CHECK: Program-controlled collection update authority.
    #[account(seeds = [b"core_authority"], bump)]
    pub authority: UncheckedAccount<'info>,
    /// CHECK: Canonical Metaplex Core executable.
    #[account(address = mpl_core::ID, executable)]
    pub core_program: UncheckedAccount<'info>,
    pub system_program: Program<'info, System>,
}

pub fn initialize_collection(ctx: Context<InitializeEquipmentCollection>, uri: String) -> Result<()> {
    require!(uri.starts_with("https://") && uri.len() <= MAX_ASSET_URI_LEN, ChainboundError::InvalidConfig);
    CreateCollectionV2CpiBuilder::new(&ctx.accounts.core_program.to_account_info())
        .collection(&ctx.accounts.collection.to_account_info())
        .update_authority(Some(&ctx.accounts.authority.to_account_info()))
        .payer(&ctx.accounts.program_authority.to_account_info())
        .system_program(&ctx.accounts.system_program.to_account_info())
        .name("Chainbound Player Equipment".to_owned())
        .uri(uri)
        .invoke_signed(&[&[b"equipment_collection", &[ctx.bumps.collection]]])?;
    Ok(())
}

/// Fixed instance UUID and immutable per-revision receipt. A fresh receipt at revision N
/// requires the finalized predecessor account at N-1 (except the first mint).
#[derive(Accounts)]
#[instruction(instance: [u8;16], revision: u32)]
pub struct WriteEquipment<'info> {
    #[account(seeds = [b"game_config"], bump = config.bump, has_one = result_authority)]
    pub config: Account<'info, GameConfig>,
    pub result_authority: Signer<'info>,
    #[account(mut)]
    pub owner: Signer<'info>,
    /// CHECK: Core ownership and collection are checked for every edit; Core creates it on mint.
    #[account(mut, seeds = [b"equipment_asset", &instance], bump)]
    pub asset: UncheckedAccount<'info>,
    /// CHECK: Unique collection with a verified program-controlled update authority.
    #[account(mut, seeds = [b"equipment_collection"], bump, owner = mpl_core::ID)]
    pub collection: UncheckedAccount<'info>,
    /// CHECK: Only this program can authorize Core attribute updates.
    #[account(seeds = [b"core_authority"], bump)]
    pub authority: UncheckedAccount<'info>,
    /// CHECK: write_asset verifies the preceding revision's PDA before any Core operation.
    pub predecessor: UncheckedAccount<'info>,
    #[account(init, payer = owner, space = 8 + 16 + 4 + 16 + 32,
        seeds = [b"equipment_edit".as_ref(), instance.as_ref(), &revision.to_le_bytes()], bump)]
    pub receipt: Account<'info, EquipmentReceipt>,
    /// CHECK: Canonical Core executable.
    #[account(address = mpl_core::ID, executable)]
    pub core_program: UncheckedAccount<'info>,
    pub system_program: Program<'info, System>,
}

#[account]
pub struct EquipmentReceipt {
    pub instance: [u8;16],
    pub revision: u32,
    pub operation: [u8;16],
    pub wallet: Pubkey,
}

#[derive(AnchorSerialize, AnchorDeserialize, Clone)]
pub struct EquipmentAppearanceAndStats {
    pub definition: String,
    pub innate: String,
    pub strength: u8,
    pub modifiers: [String; 2],
    pub modifier_strengths: [u8; 2],
    pub name: String,
    pub uri: String,
}

pub fn write_asset(ctx: Context<WriteEquipment>, instance: [u8;16], revision: u32, operation: [u8;16],
    expires_at: i64, stats: EquipmentAppearanceAndStats) -> Result<()> {
    require!(revision > 0 && instance != [0;16] && operation != [0;16], ChainboundError::InvalidConfig);
    require!(Clock::get()?.unix_timestamp <= expires_at, ChainboundError::TicketExpired);
    let valid_id = |value: &str| !value.is_empty() && value.len() <= 48 &&
        value.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'_');
    require!(valid_id(&stats.definition) && valid_id(&stats.innate) && stats.strength > 0 &&
        stats.name.len() <= MAX_ASSET_NAME_LEN && stats.uri.starts_with("https://") && stats.uri.len() <= MAX_ASSET_URI_LEN,
        ChainboundError::InvalidConfig);
    for (id, value) in stats.modifiers.iter().zip(stats.modifier_strengths) {
        require!((id.is_empty() && value == 0) || (valid_id(id) && id != &stats.innate && value > 0),
            ChainboundError::InvalidModifier);
    }
    require!(stats.modifiers[0].is_empty() || stats.modifiers[0] != stats.modifiers[1], ChainboundError::DuplicateModifier);
    require!(revision != 1 || stats.modifiers.iter().filter(|s| !s.is_empty()).count() == 1, ChainboundError::InvalidModifierCount);
    let accounts = ctx.accounts;
    // Clients supply this address explicitly because IDL seed paths cannot express subtraction.
    let (previous_receipt, _) = Pubkey::find_program_address(
        &[b"equipment_edit", &instance, &(revision - 1).to_le_bytes()],
        ctx.program_id,
    );
    require_keys_eq!(accounts.predecessor.key(), previous_receipt, ChainboundError::InvalidCoreAccount);
    validate_collection(&accounts.collection, accounts.collection.key(), accounts.authority.key())?;
    let asset = accounts.asset.to_account_info();
    let collection = accounts.collection.to_account_info();
    let authority = accounts.authority.to_account_info();
    let owner = accounts.owner.to_account_info();
    let core = accounts.core_program.to_account_info();
    let system = accounts.system_program.to_account_info();
    let authority_bump = [ctx.bumps.authority];
    let signer: &[&[u8]] = &[b"core_authority", &authority_bump];
    let attributes = Plugin::Attributes(Attributes { attribute_list: vec![
        attribute("cb.kind", "player_equipment".into()), attribute("cb.schema_version", "1".into()),
        attribute("cb.instance", hex_bytes(&instance)), attribute("cb.definition", stats.definition),
        attribute("cb.innate", stats.innate), attribute("cb.strength", stats.strength.to_string()),
        attribute("cb.modifier_1", stats.modifiers[0].clone()), attribute("cb.modifier_2", stats.modifiers[1].clone()),
        attribute("cb.strength_1", stats.modifier_strengths[0].to_string()), attribute("cb.strength_2", stats.modifier_strengths[1].to_string()),
        attribute("cb.revision", revision.to_string())
    ] });
    if revision == 1 {
        CreateV2CpiBuilder::new(&core).asset(&asset).collection(Some(&collection)).authority(Some(&authority))
            .payer(&owner).owner(Some(&owner)).system_program(&system).data_state(DataState::AccountState)
            .name(stats.name).uri(stats.uri).plugins(vec![PluginAuthorityPair {
                plugin: attributes, authority: Some(PluginAuthority::UpdateAuthority)
            }, PluginAuthorityPair {
                plugin: Plugin::PermanentFreezeDelegate(mpl_core::types::PermanentFreezeDelegate { frozen: true }),
                authority: Some(PluginAuthority::UpdateAuthority)
            }]).invoke_signed(&[signer, &[b"equipment_asset", &instance, &[ctx.bumps.asset]]])?;
    } else {
        require_keys_eq!(*accounts.predecessor.owner, crate::ID, ChainboundError::InvalidAuthority);
        let previous = EquipmentReceipt::try_deserialize(&mut &accounts.predecessor.try_borrow_data()?[..])?;
        require!(previous.instance == instance && previous.revision == revision - 1, ChainboundError::IdempotencyMismatch);
        require_keys_eq!(*asset.owner, mpl_core::ID, ChainboundError::InvalidCoreAccount);
        validate_asset_membership(&accounts.asset, accounts.owner.key(), accounts.collection.key())?;
        UpdatePluginV1CpiBuilder::new(&core).asset(&asset).collection(Some(&collection)).authority(Some(&authority))
            .payer(&owner).system_program(&system).plugin(attributes).invoke_signed(&[signer])?;
    }
    accounts.receipt.set_inner(EquipmentReceipt { instance, revision, operation, wallet: accounts.owner.key() });
    Ok(())
}
