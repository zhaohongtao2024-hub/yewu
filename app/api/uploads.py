"""文件上传 API — 案例资料、证照、股东身份证等文件上传"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.upload import save_upload_file
from app.models.user import User
from app.models.case import BizCase, CaseMaterial
from app.models.customer import CustomerCompany, CustomerShareholder
from app.schemas.case import MaterialOut

router = APIRouter(prefix="/upload", tags=["文件上传"])


@router.post("/cases/{case_id}/material")
async def upload_case_material(
    case_id: int,
    file: UploadFile = File(...),
    material_name: str = "",
    material_type: str = "send",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上传案例资料文件"""
    case = db.query(BizCase).filter(BizCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案例不存在")

    relative_path = await save_upload_file(file, "materials", case_id)

    # 创建资料记录
    material = CaseMaterial(
        case_id=case_id,
        material_name=material_name or file.filename,
        material_type=material_type,
        file_path=relative_path,
        operator_id=current_user.id,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return MaterialOut.model_validate(material)


@router.post("/companies/{company_id}/license")
async def upload_business_license(
    company_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上传公司营业执照"""
    company = db.query(CustomerCompany).filter(CustomerCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="公司不存在")

    relative_path = await save_upload_file(file, "licenses", company_id)
    company.business_license_img = relative_path
    db.commit()
    return {"file_path": relative_path, "message": "营业执照上传成功"}


@router.post("/companies/{company_id}/legal-person-id")
async def upload_legal_person_id(
    company_id: int,
    side: str = "front",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上传法人身份证（front=正面, back=反面）"""
    company = db.query(CustomerCompany).filter(CustomerCompany.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="公司不存在")

    relative_path = await save_upload_file(file, "id_cards", company_id)
    if side == "front":
        company.legal_person_id_img_front = relative_path
    else:
        company.legal_person_id_img_back = relative_path
    db.commit()
    return {"file_path": relative_path, "side": side, "message": "身份证上传成功"}


@router.post("/shareholders/{shareholder_id}/id-card")
async def upload_shareholder_id(
    shareholder_id: int,
    side: str = "front",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上传股东身份证"""
    sh = db.query(CustomerShareholder).filter(CustomerShareholder.id == shareholder_id).first()
    if not sh:
        raise HTTPException(status_code=404, detail="股东不存在")

    relative_path = await save_upload_file(file, "shareholders", shareholder_id)
    if side == "front":
        sh.id_img_front = relative_path
    else:
        sh.id_img_back = relative_path
    db.commit()
    return {"file_path": relative_path, "side": side, "message": "身份证上传成功"}
