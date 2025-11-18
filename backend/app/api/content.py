from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserRole
from app.models.content import Content, ContentVersion, ContentApproval, ContentStatus
from app.schemas.content import (
    ContentCreate, ContentUpdate, ContentResponse, ContentListResponse,
    ContentVersionCreate, ContentVersionResponse,
    ContentApprovalCreate, ContentApprovalResponse
)

router = APIRouter()

@router.post("/", response_model=ContentResponse)
async def create_content(
    content_data: ContentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Create content
    content = Content(
        title=content_data.title,
        description=content_data.description,
        content_type=content_data.content_type,
        media_url=content_data.media_url,
        thumbnail_url=content_data.thumbnail_url,
        tags=content_data.tags,
        hashtags=content_data.hashtags,
        mentions=content_data.mentions,
        owner_id=current_user.id
    )
    db.add(content)
    await db.flush()

    # Create platform versions
    for version_data in content_data.versions:
        version = ContentVersion(
            content_id=content.id,
            platform=version_data.platform,
            title=version_data.title,
            description=version_data.description,
            hashtags=version_data.hashtags,
            thumbnail_url=version_data.thumbnail_url,
            settings=version_data.settings
        )
        db.add(version)

    await db.commit()
    await db.refresh(content)

    # Load versions
    result = await db.execute(
        select(Content)
        .options(selectinload(Content.versions))
        .where(Content.id == content.id)
    )
    return result.scalar_one()

@router.get("/", response_model=ContentListResponse)
async def list_content(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[ContentStatus] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Content).where(Content.owner_id == current_user.id)

    if status:
        query = query.where(Content.status == status)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Get paginated results
    query = query.options(selectinload(Content.versions))
    query = query.offset((page - 1) * size).limit(size)
    query = query.order_by(Content.created_at.desc())

    result = await db.execute(query)
    items = result.scalars().all()

    return ContentListResponse(
        items=items,
        total=total,
        page=page,
        size=size
    )

@router.get("/{content_id}", response_model=ContentResponse)
async def get_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Content)
        .options(selectinload(Content.versions))
        .where(Content.id == content_id)
    )
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )

    # Check ownership
    if content.owner_id != current_user.id and current_user.role not in [UserRole.ADMIN, UserRole.MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    return content

@router.put("/{content_id}", response_model=ContentResponse)
async def update_content(
    content_id: int,
    content_update: ContentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Content)
        .options(selectinload(Content.versions))
        .where(Content.id == content_id)
    )
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )

    if content.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    # Update fields
    update_data = content_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(content, field, value)

    await db.commit()
    await db.refresh(content)

    return content

@router.delete("/{content_id}")
async def delete_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Content).where(Content.id == content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )

    if content.owner_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )

    await db.delete(content)
    await db.commit()

    return {"message": "Content deleted successfully"}

@router.post("/{content_id}/versions", response_model=ContentVersionResponse)
async def add_content_version(
    content_id: int,
    version_data: ContentVersionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check content exists and user owns it
    result = await db.execute(select(Content).where(Content.id == content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    if content.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    version = ContentVersion(
        content_id=content_id,
        platform=version_data.platform,
        title=version_data.title,
        description=version_data.description,
        hashtags=version_data.hashtags,
        thumbnail_url=version_data.thumbnail_url,
        settings=version_data.settings
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)

    return version

@router.post("/{content_id}/submit-for-approval")
async def submit_for_approval(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Content).where(Content.id == content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    if content.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    content.status = ContentStatus.PENDING_APPROVAL
    await db.commit()

    return {"message": "Content submitted for approval"}

@router.post("/{content_id}/approve", response_model=ContentApprovalResponse)
async def approve_content(
    content_id: int,
    approval_data: ContentApprovalCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role not in [UserRole.ADMIN, UserRole.MANAGER]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    result = await db.execute(select(Content).where(Content.id == content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    # Create approval record
    approval = ContentApproval(
        content_id=content_id,
        approver_id=current_user.id,
        status=approval_data.status,
        comments=approval_data.comments
    )
    db.add(approval)

    # Update content status
    if approval_data.status == "approved":
        content.status = ContentStatus.APPROVED
    else:
        content.status = ContentStatus.DRAFT

    await db.commit()
    await db.refresh(approval)

    return approval
