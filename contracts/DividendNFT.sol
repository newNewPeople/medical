// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {ERC721Enumerable} from "@openzeppelin/contracts/token/ERC721/extensions/ERC721Enumerable.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

/**
 * DividendNFT
 *
 * - Mint a fixed (or adjustable) amount of NFTs (owner-only)
 * - NFT is transferable
 * - Each NFT can be activated by paying 100 USDT (or any ERC20 chosen)
 * - Dividends are distributed daily at 24:00 (UTC) via "round settlement"
 * - Each round: split all new deposits (USDT + reward token) equally across activated NFTs
 * - Holders can claim accrued USDT + reward token by tokenId
 */
contract DividendNFT is ERC721Enumerable, Ownable {
  using SafeERC20 for IERC20;

  error NotTokenOwner();
  error AlreadyActivated();
  error NotActivated();
  error NoActivatedNFTs();
  error RoundNotEnded();
  error ActivationPaymentTooLow();
  error InvalidDaySeconds();
  error MaxSupplyExceeded();

  event Activated(uint256 indexed tokenId, address indexed payer);
  event Deposited(address indexed token, address indexed from, uint256 amount);
  event RoundSettled(uint256 indexed roundId, uint256 usdtPerNFT, uint256 rewardPerNFT, uint256 activatedCount);
  event Claimed(uint256 indexed tokenId, address indexed to, uint256 usdtAmount, uint256 rewardAmount);

  IERC20 public immutable usdt;
  IERC20 public immutable rewardToken;

  uint256 public immutable activationPriceUsdt; // 100e6 for USDT-6, or 100e18 for 18-decimals tokens
  uint256 public immutable daySeconds; // typically 86400
  uint256 public immutable epoch0; // anchor timestamp; end-of-day is derived from this

  uint256 public maxSupply;
  uint256 public nextTokenId = 1;

  // activation state
  mapping(uint256 tokenId => bool) public activated;
  uint256 public activatedCount;

  // round state
  uint256 public currentRoundId; // starts at 0, first settlement makes it 1
  uint256 public lastSettledDayIndex; // number of full days since epoch0 that have been settled

  // deposits tracking since last settlement
  uint256 public pendingUsdt;
  uint256 public pendingReward;

  // per-round per-activated-NFT allocation
  mapping(uint256 roundId => uint256) public usdtPerActivatedNFT;
  mapping(uint256 roundId => uint256) public rewardPerActivatedNFT;

  // per token claim cursor and accrued remainder (from activation timing)
  mapping(uint256 tokenId => uint256) public lastClaimedRound;

  constructor(
    string memory name_,
    string memory symbol_,
    address owner_,
    IERC20 usdt_,
    IERC20 rewardToken_,
    uint256 activationPriceUsdt_,
    uint256 daySeconds_,
    uint256 epoch0_,
    uint256 maxSupply_
  ) ERC721(name_, symbol_) Ownable() {
    if (daySeconds_ == 0) revert InvalidDaySeconds();
    usdt = usdt_;
    rewardToken = rewardToken_;
    activationPriceUsdt = activationPriceUsdt_;
    daySeconds = daySeconds_;
    epoch0 = epoch0_;
    maxSupply = maxSupply_;
    _transferOwnership(owner_);
  }

  // -------- Minting --------

  function ownerMint(address to, uint256 quantity) external onlyOwner {
    if (nextTokenId + quantity - 1 > maxSupply) revert MaxSupplyExceeded();
    for (uint256 i = 0; i < quantity; i++) {
      _safeMint(to, nextTokenId);
      nextTokenId++;
    }
  }

  function setMaxSupply(uint256 newMaxSupply) external onlyOwner {
    require(newMaxSupply >= totalSupply(), "below totalSupply");
    maxSupply = newMaxSupply;
  }

  // -------- Activation --------

  function activate(uint256 tokenId) external {
    if (_ownerOf(tokenId) == address(0)) revert();
    if (ownerOf(tokenId) != msg.sender) revert NotTokenOwner();
    if (activated[tokenId]) revert AlreadyActivated();

    // settle past rounds so activation starts cleanly from next round
    _settleIfNeeded();

    if (activationPriceUsdt == 0) revert ActivationPaymentTooLow();
    usdt.safeTransferFrom(msg.sender, address(this), activationPriceUsdt);

    activated[tokenId] = true;
    activatedCount += 1;

    // start claiming from currentRoundId (nothing before activation)
    lastClaimedRound[tokenId] = currentRoundId;

    // activation fee becomes part of pending USDT for next distribution
    pendingUsdt += activationPriceUsdt;

    emit Activated(tokenId, msg.sender);
  }

  // -------- Deposits --------

  /**
   * Anyone can deposit USDT or rewardToken into the pool.
   * Deposits are counted towards the next settlement.
   */
  function depositUsdt(uint256 amount) external {
    usdt.safeTransferFrom(msg.sender, address(this), amount);
    pendingUsdt += amount;
    emit Deposited(address(usdt), msg.sender, amount);
  }

  function depositReward(uint256 amount) external {
    rewardToken.safeTransferFrom(msg.sender, address(this), amount);
    pendingReward += amount;
    emit Deposited(address(rewardToken), msg.sender, amount);
  }

  // -------- Settlement (daily at 24:00 UTC) --------

  function currentDayIndex() public view returns (uint256) {
    if (block.timestamp < epoch0) return 0;
    return (block.timestamp - epoch0) / daySeconds;
  }

  function dayEndTimestamp(uint256 dayIndex) public view returns (uint256) {
    return epoch0 + (dayIndex + 1) * daySeconds;
  }

  function canSettle() public view returns (bool) {
    uint256 dayIdx = currentDayIndex();
    if (dayIdx <= lastSettledDayIndex) return false;
    // ensure we crossed the end of the previous day
    return block.timestamp >= dayEndTimestamp(lastSettledDayIndex);
  }

  function settle() external {
    _settleIfNeeded();
  }

  function _settleIfNeeded() internal {
    if (!canSettle()) return;
    if (activatedCount == 0) revert NoActivatedNFTs();

    // settle exactly one day per call to keep gas bounded
    // allocate pending pools equally
    uint256 usdtShare = pendingUsdt / activatedCount;
    uint256 rewardShare = pendingReward / activatedCount;

    currentRoundId += 1;
    usdtPerActivatedNFT[currentRoundId] = usdtShare;
    rewardPerActivatedNFT[currentRoundId] = rewardShare;

    // keep remainder in pending for next round
    pendingUsdt = pendingUsdt - (usdtShare * activatedCount);
    pendingReward = pendingReward - (rewardShare * activatedCount);

    lastSettledDayIndex += 1;

    emit RoundSettled(currentRoundId, usdtShare, rewardShare, activatedCount);
  }

  // -------- Claiming --------

  function claim(uint256 tokenId, address to) external {
    if (ownerOf(tokenId) != msg.sender) revert NotTokenOwner();
    if (!activated[tokenId]) revert NotActivated();

    // allow settlement before claiming so user gets the latest round if ended
    if (canSettle()) {
      _settleIfNeeded();
    }

    uint256 fromRound = lastClaimedRound[tokenId] + 1;
    uint256 toRound = currentRoundId;
    if (fromRound > toRound) {
      emit Claimed(tokenId, to, 0, 0);
      return;
    }

    uint256 usdtAmount;
    uint256 rewardAmount;
    for (uint256 r = fromRound; r <= toRound; r++) {
      usdtAmount += usdtPerActivatedNFT[r];
      rewardAmount += rewardPerActivatedNFT[r];
    }

    lastClaimedRound[tokenId] = toRound;

    if (usdtAmount > 0) usdt.safeTransfer(to, usdtAmount);
    if (rewardAmount > 0) rewardToken.safeTransfer(to, rewardAmount);

    emit Claimed(tokenId, to, usdtAmount, rewardAmount);
  }
}

