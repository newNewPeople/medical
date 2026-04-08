const { expect } = require("chai");
const { ethers } = require("hardhat");

const DAY = 24 * 60 * 60;

describe("DividendNFT", function () {
  async function deploy() {
    const [owner, alice, bob, carol] = await ethers.getSigners();

    const Mock = await ethers.getContractFactory("MockERC20");
    const usdt = await Mock.deploy("USDT", "USDT", 6);
    const reward = await Mock.deploy("RWD", "RWD", 18);

    const now = (await ethers.provider.getBlock("latest")).timestamp;
    const epoch0 = now - (now % DAY); // align to day boundary

    const DividendNFT = await ethers.getContractFactory("DividendNFT");
    const nft = await DividendNFT.deploy(
      "DividendNFT",
      "DNFT",
      owner.address,
      usdt.target,
      reward.target,
      100n * 10n ** 6n,
      DAY,
      epoch0,
      10
    );

    // mint some NFTs
    await nft.connect(owner).ownerMint(alice.address, 2); // #1,#2
    await nft.connect(owner).ownerMint(bob.address, 1); // #3

    // fund users
    await usdt.mint(alice.address, 1000n * 10n ** 6n);
    await usdt.mint(bob.address, 1000n * 10n ** 6n);
    await reward.mint(carol.address, 1000n * 10n ** 18n);
    await usdt.mint(carol.address, 1000n * 10n ** 6n);

    // approvals
    await usdt.connect(alice).approve(nft.target, ethers.MaxUint256);
    await usdt.connect(bob).approve(nft.target, ethers.MaxUint256);
    await usdt.connect(carol).approve(nft.target, ethers.MaxUint256);
    await reward.connect(carol).approve(nft.target, ethers.MaxUint256);

    return { owner, alice, bob, carol, usdt, reward, nft, epoch0 };
  }

  it("requires owner to activate", async () => {
    const { bob, nft } = await deploy();
    await expect(nft.connect(bob).activate(1)).to.be.revertedWithCustomError(nft, "NotTokenOwner");
  });

  it("activation takes 100 USDT and marks token activated", async () => {
    const { alice, usdt, nft } = await deploy();
    const before = await usdt.balanceOf(alice.address);
    await nft.connect(alice).activate(1);
    const after = await usdt.balanceOf(alice.address);
    expect(before - after).to.equal(100n * 10n ** 6n);
    expect(await nft.activated(1)).to.equal(true);
  });

  it("settles and splits pending deposits equally across activated NFTs", async () => {
    const { alice, bob, carol, usdt, reward, nft, epoch0 } = await deploy();

    await nft.connect(alice).activate(1);
    await nft.connect(bob).activate(3);

    // deposits for the day (in addition to activation fees already in pending)
    await usdt.connect(carol).transfer(nft.target, 0); // noop just to ensure token exists
    await nft.connect(carol).depositUsdt(50n * 10n ** 6n);
    await nft.connect(carol).depositReward(20n * 10n ** 18n);

    // move past end of day 0 -> enable settle for day 1
    await ethers.provider.send("evm_setNextBlockTimestamp", [epoch0 + DAY + 1]);
    await ethers.provider.send("evm_mine");

    await nft.settle();

    // pending USDT includes 2 activation fees (200) + 50 deposit = 250, activatedCount=2 => 125 each
    expect(await nft.currentRoundId()).to.equal(1);
    expect(await nft.usdtPerActivatedNFT(1)).to.equal(125n * 10n ** 6n);
    expect(await nft.rewardPerActivatedNFT(1)).to.equal(10n * 10n ** 18n);
  });

  it("claim pays current owner after transfer", async () => {
    const { alice, bob, carol, usdt, reward, nft, epoch0 } = await deploy();

    await nft.connect(alice).activate(1);
    await nft.connect(bob).activate(3);
    await nft.connect(carol).depositUsdt(0);
    await nft.connect(carol).depositReward(10n * 10n ** 18n);

    await ethers.provider.send("evm_setNextBlockTimestamp", [epoch0 + DAY + 1]);
    await ethers.provider.send("evm_mine");
    await nft.settle();

    // transfer token 1 from alice to bob then bob can claim
    await nft.connect(alice)["safeTransferFrom(address,address,uint256)"](alice.address, bob.address, 1);
    await expect(nft.connect(alice).claim(1, alice.address)).to.be.revertedWithCustomError(nft, "NotTokenOwner");

    const bobRewardBefore = await reward.balanceOf(bob.address);
    await nft.connect(bob).claim(1, bob.address);
    const bobRewardAfter = await reward.balanceOf(bob.address);
    expect(bobRewardAfter - bobRewardBefore).to.equal(5n * 10n ** 18n); // 10/2
  });
});

