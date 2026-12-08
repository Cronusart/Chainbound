using System.Collections.Generic;
using NUnit.Framework;
using SignalJam.UI.MenuNavigation;

namespace Chainbound.Combat.Tests
{
    public sealed class ProfileCardModelBuilderTests
    {
        [Test]
        public void NoData_StillFillsEveryFieldPlainly()
        {
            ProfileCardModel card = ProfileCardModelBuilder.Build(new ProfileCardInputs());

            Assert.That(card.DisplayName, Is.EqualTo("$PLAYER"));
            Assert.That(card.StatusStamp, Is.EqualTo("GUEST"));
            Assert.That(card.StudentNumber, Is.EqualTo(ProfileCardModelBuilder.PendingStudentNumber));
            Assert.That(card.EnrolledLine, Is.EqualTo("Enrolled —"));
            Assert.That(card.Title, Is.EqualTo("Freshman"));
            Assert.That(card.SpeciesLine, Is.EqualTo("0/18"));
            Assert.That(card.Head.IsEmpty && card.Body.IsEmpty, Is.True);
            Assert.That(card.Head.Name, Is.EqualTo(ProfileGearChip.NothingOnFile));
            Assert.That(card.Partner, Is.Null);
            Assert.That(card.Achievements.Count, Is.EqualTo(8), "five capture achievements and three species milestones");
            Assert.That(card.EarnedAchievements, Is.Zero);
            Assert.That(card.Career.Count, Is.EqualTo(ProfileCardFormatter.CareerLabels.Length));
            Assert.That(card.CaptureRecord[0], Is.EqualTo("Captures 0"));
        }

        [Test]
        public void CaptureRecord_ShowsARateOnlyWhenTheTriesCoverTheCaptures()
        {
            string Line(int captures, int attempts) => ProfileCardModelBuilder.Build(new ProfileCardInputs
            {
                Stats = new PlayerStatsSnapshot { totalCaptures = captures, captureAttempts = attempts },
            }).CaptureRecord[0];

            Assert.That(Line(3, 5), Is.EqualTo("Captures 3 of 5 tries (60%)"));
            Assert.That(Line(42, 0), Is.EqualTo("Captures 42"), "no tries on record");
            Assert.That(Line(5, 3), Is.EqualTo("Captures 5"), "fewer tries on record than captures");
        }

        [Test]
        public void GearCaption_CarriesTheRarityOnceSomethingIsWorn()
        {
            Assert.That(ProfileGearChipView.Caption(ProfileGearChip.Empty("body")), Is.EqualTo("Body"));
            Assert.That(ProfileGearChipView.Caption(new ProfileGearChip { Slot = "head", IsEmpty = false, Name = "Signal Visor", Rarity = "Epic" }),
                Is.EqualTo("Head · Epic"));
            Assert.That(ProfileGearChipView.Caption(new ProfileGearChip { Slot = "body", IsEmpty = false, Name = "Wideband Rig" }),
                Is.EqualTo("Body"));
        }

        [Test]
        public void StudentNumber_IsStableAndNeverShowsTheProfileId()
        {
            const string id = "6f1c2a90-55b1-4c8e-9a2d-0d3e8f7b1c44";
            string number = ProfileCardModelBuilder.StudentNumber(id);

            Assert.That(number, Does.Match(@"^No\. [0-9A-F]{4}-[0-9A-F]{4}$"));
            Assert.That(ProfileCardModelBuilder.StudentNumber(" " + id.ToUpperInvariant() + " "), Is.EqualTo(number));
            Assert.That(ProfileCardModelBuilder.StudentNumber("another-profile"), Is.Not.EqualTo(number));
            Assert.That(number, Does.Not.Contain(id.Substring(0, 4)).IgnoreCase);
        }

        [Test]
        public void Title_IsTheLastRungReached()
        {
            Assert.That(ProfileCardModelBuilder.Title(null, 0, 0, 0), Is.EqualTo("Freshman"));
            Assert.That(ProfileCardModelBuilder.Title(null, 1, 0, 1), Is.EqualTo("Field Recruit"));
            Assert.That(ProfileCardModelBuilder.Title(null, 6, 0, 5), Is.EqualTo("Specimen Collector"));
            Assert.That(ProfileCardModelBuilder.Title(null, 6, 10, 5), Is.EqualTo("Arena Regular"));
            Assert.That(ProfileCardModelBuilder.Title(null, 0, 0, 18), Is.EqualTo("Valedictorian"));

            var custom = new List<ProfileTitleRule>
            {
                new ProfileTitleRule { title = "Visitor" },
                new ProfileTitleRule { title = "Duelist", minWins = 3 },
            };
            Assert.That(ProfileCardModelBuilder.Title(custom, 0, 2, 0), Is.EqualTo("Visitor"));
            Assert.That(ProfileCardModelBuilder.Title(custom, 0, 3, 0), Is.EqualTo("Duelist"));
        }

        [Test]
        public void Species_PreferTheDexAndEarnMilestones()
        {
            var stats = new PlayerStatsSnapshot { uniqueSpeciesCaptured = 4 };
            ProfileCardModel fromStats = ProfileCardModelBuilder.Build(new ProfileCardInputs { Stats = stats });
            ProfileCardModel fromDex = ProfileCardModelBuilder.Build(new ProfileCardInputs { Stats = stats, DexFiled = 9 });
            ProfileCardModel overflow = ProfileCardModelBuilder.Build(new ProfileCardInputs { DexFiled = 40 });

            Assert.That(fromStats.SpeciesLine, Is.EqualTo("4/18"));
            Assert.That(fromDex.SpeciesLine, Is.EqualTo("9/18"));
            Assert.That(fromDex.SpeciesFill, Is.EqualTo(0.5f).Within(0.0001f));
            Assert.That(overflow.SpeciesFiled, Is.EqualTo(18), "never more than the register holds");

            List<ProfileAchievementStamp> dex = fromDex.Achievements.FindAll(stamp => stamp.IsDexMilestone);
            Assert.That(dex.ConvertAll(stamp => stamp.Label), Is.EqualTo(new[] { "5 species", "9 species", "All 18" }));
            Assert.That(dex.ConvertAll(stamp => stamp.Earned), Is.EqualTo(new[] { true, true, false }));
            Assert.That(dex[2].Detail, Is.EqualTo("9 more to file"));
        }

        [Test]
        public void CaptureAchievements_ComeFromIdsRecordsOrTheServerCatalog()
        {
            var stats = new PlayerStatsSnapshot
            {
                captureAchievementIds = new List<string> { "first_lock" },
                captureAchievements = new List<CaptureAchievementRecord>
                {
                    new CaptureAchievementRecord { id = "entangler", name = "Entangler", unlockedAt = "2026-11-12T08:30:00Z" },
                },
            };
            ProfileCardModel card = ProfileCardModelBuilder.Build(new ProfileCardInputs { Stats = stats });
            ProfileAchievementStamp firstLock = card.Achievements.Find(stamp => stamp.Id == "first_lock");
            ProfileAchievementStamp entangler = card.Achievements.Find(stamp => stamp.Id == "entangler");

            Assert.That(firstLock.Earned && entangler.Earned, Is.True);
            Assert.That(entangler.Detail, Is.EqualTo("Earned 12 Nov 2026"));
            Assert.That(card.Achievements.Find(stamp => stamp.Id == "clean_signal").Earned, Is.False);

            stats.captureAchievementCatalog = new List<CaptureAchievementRecord>
            {
                new CaptureAchievementRecord { id = "first_lock", name = "First Lock" },
                new CaptureAchievementRecord { id = "night_owl", name = "Night Owl", description = "Capture after dark." },
            };
            ProfileCardModel fromServer = ProfileCardModelBuilder.Build(new ProfileCardInputs { Stats = stats });
            Assert.That(fromServer.Achievements.FindAll(stamp => !stamp.IsDexMilestone).ConvertAll(stamp => stamp.Label),
                Is.EqualTo(new[] { "First Lock", "Night Owl" }), "the server's catalog decides the capture stamps");

            stats.captureAchievementCatalog = new List<CaptureAchievementRecord>
            {
                new CaptureAchievementRecord { id = "zebra_run", name = "Zebra Run" },
                new CaptureAchievementRecord { id = "entangler", name = "Entangler" },
                new CaptureAchievementRecord { id = "aurora", name = "Aurora" },
                new CaptureAchievementRecord { id = "first_lock", name = "First Lock" },
            };
            ProfileCardModel unordered = ProfileCardModelBuilder.Build(new ProfileCardInputs { Stats = stats });
            Assert.That(unordered.Achievements.FindAll(stamp => !stamp.IsDexMilestone).ConvertAll(stamp => stamp.Label),
                Is.EqualTo(new[] { "First Lock", "Entangler", "Aurora", "Zebra Run" }), "known ones in order, new ones by name");
        }

        [Test]
        public void Gear_ShowsTheWornPieceOrUtilityGearOrNothing()
        {
            var equipment = new EquipmentState
            {
                recipes = new[] { new EquipmentRecipe { definition_id = "apprentices_cap", display_name = "Apprentice's Cap", rarity = "RARE" } },
                items = new[]
                {
                    new EquipmentInstance { instance_id = "cap", definition_id = "apprentices_cap", slot = "head", equipped = true, effect_id = "favor", strength = 2 },
                },
            };
            ProfileCardModel card = ProfileCardModelBuilder.Build(new ProfileCardInputs
            {
                Equipment = equipment,
                UtilityBodyItemId = "wideband_rig",
                ItemName = id => id == "wideband_rig" ? "Wideband Rig" : "",
                DescribeEffect = (effect, strength) => $"{effect} +{strength}",
            });

            Assert.That(card.Head.Name, Is.EqualTo("Apprentice's Cap"));
            Assert.That(card.Head.Rarity, Is.EqualTo("Rare"));
            Assert.That(card.Head.Effect, Is.EqualTo("favor +2"));
            Assert.That(card.Head.WearableId, Is.EqualTo("apprentices_cap"));
            Assert.That(card.Body.Name, Is.EqualTo("Wideband Rig"));
            Assert.That(card.Body.ItemId, Is.EqualTo("wideband_rig"));
            Assert.That(card.Body.Rarity, Is.EqualTo("Utility"));

            ProfileCardModel bare = ProfileCardModelBuilder.Build(new ProfileCardInputs { Equipment = equipment, HighlightSlot = " HEAD " });
            Assert.That(bare.Body.IsEmpty, Is.True);
            Assert.That(bare.HighlightSlot, Is.EqualTo("head"));
        }

        [Test]
        public void Partner_IsThePartyLeadNamedPlainly()
        {
            var lead = new PlayerRosterEntry
            {
                isPartyMember = true,
                partySlot = 0,
                snapshot = new ChainlingSnapshot { speciesId = "keyper", displayName = "", stars = 3 },
            };
            ProfileCardModel card = ProfileCardModelBuilder.Build(new ProfileCardInputs
            {
                PartnerEntry = lead,
                SpeciesName = id => id == "keyper" ? "Keyper" : "",
            });

            Assert.That(card.Partner, Is.Not.Null);
            Assert.That(card.Partner.Name, Is.EqualTo("Keyper"), "no nickname: the species name");
            Assert.That(card.Partner.Stars, Is.EqualTo(3));
        }

        [Test]
        public void Enrolled_ReadsTheServerTimestamp()
        {
            var stats = new PlayerStatsSnapshot { enrolledAt = "2026-09-03T17:04:11.512+00:00", displayName = "Noor" };
            ProfileCardModel card = ProfileCardModelBuilder.Build(new ProfileCardInputs { Stats = stats, Guest = false, ProfileId = "p" });

            Assert.That(card.EnrolledLine, Is.EqualTo("Enrolled 03 Sep 2026"));
            Assert.That(card.DisplayName, Is.EqualTo("$Noor"));
            Assert.That(card.StatusStamp, Is.EqualTo("SECURED"));
        }

        [Test]
        public void Status_IsSecuredOnlyWithAProfile()
        {
            ProfileCardModel noProfile = ProfileCardModelBuilder.Build(new ProfileCardInputs { Guest = false, ProfileId = " " });
            ProfileCardModel secured = ProfileCardModelBuilder.Build(new ProfileCardInputs { Guest = false, ProfileId = "p" });
            ProfileCardModel guest = ProfileCardModelBuilder.Build(new ProfileCardInputs { Guest = true, ProfileId = "p" });

            Assert.That(noProfile.StatusStamp, Is.EqualTo("GUEST"), "a session with no profile behind it");
            Assert.That(noProfile.Guest, Is.True);
            Assert.That(secured.StatusStamp, Is.EqualTo("SECURED"));
            Assert.That(guest.StatusStamp, Is.EqualTo("GUEST"));
        }
    }
}
