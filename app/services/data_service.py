"""
Data processing service for business logic.
"""

from app.models.common.audit_trail import AuditTrail
from app.models.finance.timesheet import Timesheet
from app.models.finance.timesheet_detail import TimesheetDetail
from app.models.finance.timesheet_document import TimesheetDocument
from app.models.finance.timesheet_perdiem import TimesheetPerdiem
from app.models.views.vw_project_min import VwProjectMin
from app.models.finance.project_task import ProjectTask
from app.schemas.timesheet import TimesheetCreate
from sqlalchemy import select, func
from sqlalchemy import update
from app.models.finance.timesheet_batch_document import TimesheetBatchDocument

import os
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import date, datetime, timedelta, timezone
import difflib
from asyncio import subprocess
import difflib
import json
from pprint import pp
from pydoc import doc
import re
import tempfile
from PIL import Image
from urllib.parse import quote
from dateutil import parser as dt_parser
import requests
from app.constants.timesheet import (
    AuditItemTypeConstants,
    DocumentPositionConstants,
    TimesheetBatchDocumentStatus,
    TimesheetBatchStatus,
    TimesheetStatusConstants,
)
from app.models.common.document import Document as DocumentModel
from app.models.finance.timesheet_batch import TimesheetBatch
import structlog
import pandas as pd
from azure.storage.blob.aio import BlobServiceClient
from .timesheet_data_service import TimesheetDataService
from app.core.database import get_db_session
from sqlalchemy.ext.asyncio import AsyncSession
from azure.storage.blob.aio import BlobServiceClient
from azure.storage.blob import generate_blob_sas, BlobSasPermissions
from pdf2image import convert_from_path
from urllib.parse import quote
import fitz  # PyMuPDF
import io
from io import BytesIO
from sqlalchemy import update
from pydantic import BaseModel, Field

# logger = structlog.get_logger("app.services.data_service")

logger = structlog.get_logger("app.timesheet")


class BatchService:
    """Service for handling batch operations, including file uploads and processing"""

    def __init__(
        self, azure_blob_container_name: str, #ai_azure_blob_container_name: str
    ):
        self.logger = structlog.get_logger(__name__)
        """Initialize Azure Blob Storage attributes"""
        self.blob_connection_string = os.getenv("AzureWebJobsStorage")
        self.blob_default_container_name = azure_blob_container_name
        #self.ai_blob_connection_string = os.getenv("AI_AZURE_BLOB_CONNECTION_STRING")
        #self.ai_blob_connection_string = ai_azure_blob_container_name

    # Hour type mapping
    HOUR_TYPE_MAP = {
        "regular": 1,
        "overtime": 2,
        "doubletime": 3,
        "holiday": 4,
        "sick": 5,
        "timeoff": 6,
        "vacation": 7,
        "dispute": 8,
        "orientation": 36,
        "travel": 37,
        "callback": 31,
        "oncall": 30,
        "billable": 1,
        "default": 1,
        "flatrate": 12,
        "perdiem": 37,
    }

    @staticmethod
    async def validate_pdf(data: bytes) -> None:
        """Validate if the provided bytes represent a valid PDF file"""
        try:
            # Use fitz (PyMuPDF) for validation instead of PyPDF2
            pdf = fitz.open(stream=data, filetype="pdf")
            # Try to access the first page to validate the PDF
            _ = pdf.load_page(0)
            pdf.close()
        except Exception as e:
            raise ValueError(f"Invalid PDF file: {str(e)}")

    @staticmethod
    async def validate_image(data: bytes) -> None:
        """Validate if the provided bytes represent a valid image file"""
        try:
            img = Image.open(BytesIO(data))
            img.verify()
        except Exception as e:
            raise ValueError(f"Invalid image file: {str(e)}")

    @staticmethod
    def get_file_type(data: bytes, filename: str = "") -> str:
        """Determine file type based on content and filename"""
        # Check file signature (magic numbers)
        if data.startswith(b'%PDF'):
            return 'pdf'
        elif data.startswith(b'\xff\xd8\xff'):
            return 'jpeg'
        elif data.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'png'
        
        # Fallback to filename extension
        if filename:
            filename_lower = filename.lower()
            if filename_lower.endswith('.pdf'):
                return 'pdf'
            elif filename_lower.endswith(('.jpg', '.jpeg')):
                return 'jpeg'
            elif filename_lower.endswith('.png'):
                return 'png'
        
        return 'unknown'

    # async def upload_to_azure(self, file_bytes: bytes, blob_name: str) -> str:
    #     """Uploads file bytes to Azure Blob Storage"""

    #     try:
    #         blob_service_client = BlobServiceClient.from_connection_string(
    #             self.ai_blob_connection_string
    #         )
    #         container_client = blob_service_client.get_container_client(
    #             self.ai_blob_container
    #         )

    #         if not await container_client.exists():
    #             await container_client.create_container()

    #         blob_client = container_client.get_blob_client(blob_name)
    #         await blob_client.upload_blob(file_bytes, overwrite=True)

    #         # Generate a SAS token for this blob
    #         sas_token = generate_blob_sas(
    #             account_name=blob_service_client.account_name,
    #             container_name=self.ai_blob_container,
    #             blob_name=blob_name,
    #             account_key=blob_service_client.credential.account_key,
    #             permission=BlobSasPermissions(read=True),
    #             expiry=datetime.utcnow() + timedelta(hours=1),
    #         )

    #         # Return full URL with SAS token
    #         return f"https://{blob_service_client.account_name}.blob.core.windows.net/{self.ai_blob_container}/{quote(blob_name)}?{sas_token}"
    #         # return f"{self.AI_AZURE_BLOB_CONTAINER_NAME}/{blob_name}"

    #     except Exception as e:
    #         self.logger.error(f"Azure upload failed: {str(e)}")
    #         raise RuntimeError(f"Blob upload failed: {str(e)}")
 
    
    async def create_bulk_process(
        self,
        db: AsyncSession,
        batch_name: str,
        project_id: int,
        documents: List[dict],
        start_date: date,
        end_date: date,
        user_id: int,
        ip_address: str,
    ):
        """Create a bulk process batch from existing document URLs"""
        try:
            # Create batch record
            batch = TimesheetBatch(
                batch_name=batch_name,
                status_id=TimesheetBatchStatus.YET_TO_PROCESS[0],
                created_by=user_id,
                created_from_ip=ip_address,
                modified_by=user_id,
                modified_from_ip=ip_address,
            )
            db.add(batch)
            await db.commit()
            await db.refresh(batch)

            document_ids = []
            for doc in documents:
                # Create document record
                document = DocumentModel(
                    display_name=doc["document_name"],
                    file_path_name=doc["doc_url"],
                    valid_from_date=datetime.utcnow().date(),
                    # Set default values for other required fields
                    file_path_id=0,
                    valid_till_date=date(9999, 12, 31),
                    does_sign_required=False,
                    previous_doc_id=None,
                    status_id=None,
                    do_not_schedule=False,
                )
                db.add(document)
                await db.commit()
                await db.refresh(document)
                document_ids.append(document.document_id)

                # Create batch document association
                batch_doc = TimesheetBatchDocument(
                    batch_id=batch.batch_id,
                    document_id=document.document_id,
                    project_id=project_id,
                    status_id=TimesheetBatchDocumentStatus.NOT_STARTED[0],
                    start_date=start_date,
                    end_date=end_date,
                    created_by=user_id,
                    created_from_ip=ip_address,
                    modified_by=user_id,
                    modified_from_ip=ip_address,
                )
                db.add(batch_doc)

            await db.commit()

            return {"batch": batch, "document_ids": document_ids}

        except Exception as e:
            await db.rollback()
            logger.error(f"Bulk process creation failed: {str(e)}")
            raise

    async def process_batch_documents(
        self,
        db: AsyncSession,
        batch_id: int,
        user_id: int,
        document_count: int,
        start_date: date,
        end_date: date,
        project_id: int,
        connection_id: str,
    ):
        """Background task to process documents in a batch"""
        async with get_db_session(connection_id=connection_id) as db:
            try:
                # Get batch
                batch = await db.get(TimesheetBatch, batch_id)
                if not batch:
                    logger.error(f"Batch not found: {batch_id}")
                    return

                # Update batch status to processing
                batch.status_id = TimesheetBatchStatus.IN_PROCESS[0]
                batch.modified_by = user_id
                batch.modified_on = datetime.utcnow()
                await db.commit()

                # Get documents for this batch
                result = await db.execute(
                    select(TimesheetBatchDocument).where(
                        TimesheetBatchDocument.batch_id == batch_id
                    )
                )
                documents = result.scalars().all()
                result.close()  # Explicitly close the result

                success_count = 0
                for doc in documents:
                    try:
                        logger.info(f"Processing document ID: {doc.document_id}")
                        # Process each document
                        process_success = await self.process_single_document(
                            db,
                            doc,
                            user_id,
                            doc.created_from_ip,
                            document_count,
                            start_date,
                            end_date,
                            project_id,
                        )
                        status_result = await db.execute(
                            select(TimesheetBatchDocument.status_id).where(
                                TimesheetBatchDocument.document_id == doc.document_id
                            )
                        )
                        status_document_id = (
                            status_result.scalar_one_or_none()
                        )  # Gets just the status_id value
                        status_result.close()  # Explicitly close the result
                        logger.info(f"Status Document ID: {status_document_id}")
                        if status_document_id == 1360:
                            process_success = True
                        else:
                            process_success = False

                        if process_success:
                            doc.status_id = TimesheetBatchDocumentStatus.COMPLETED[0]
                            success_count += 1
                        else:
                            doc.status_id = TimesheetBatchDocumentStatus.FAILED[0]
                            #doc.reason_notes = "Processing failed"

                        doc.completed_on = datetime.utcnow()
                        await db.commit()
                        logger.info(
                            f"Document ID {doc.document_id} processed successfully"
                        )
                    except Exception as e:
                        logger.error(
                            f"Error processing document ID {doc.document_id}: {str(e)}"
                        )
                        doc.status_id = TimesheetBatchDocumentStatus.FAILED[0]
                        doc.reason_notes = str(e)[:500]
                        await db.commit()

                # Update batch status based on results
                total_docs = len(documents)
                logger.info(
                    f"Total documents processed: {total_docs}, Success count: {success_count}"
                )
                if success_count == total_docs:
                    batch.status_id = TimesheetBatchStatus.PROCESSED[0]
                elif success_count > 0:
                    batch.status_id = TimesheetBatchStatus.COMPLETED_WITH_ERROR[0]
                else:
                    batch.status_id = TimesheetBatchStatus.FAILED[0]
                logger.info(f"Batch {batch_id} status updated to {batch.status_id}")

                batch.modified_on = datetime.utcnow()
                await db.commit()

                logger.info(
                    f"Completed processing batch {batch_id}: "
                    f"{success_count}/{total_docs} documents processed successfully"
                )

            except Exception as e:
                logger.error(f"Error processing batch {batch_id}: {str(e)}")
                try:
                    batch = await db.get(TimesheetBatch, batch_id)
                    if batch:
                        batch.status_id = TimesheetBatchStatus.FAILED[0]
                        await db.commit()
                except Exception as commit_error:
                    logger.error(
                        f"Failed to update batch status for batch {batch_id}: {str(commit_error)}"
                    )

    async def process_single_document(
        self,
        db: AsyncSession,
        batch_doc: TimesheetBatchDocument,
        user_id: int,
        created_from_ip: str,
        document_count: int,
        start_date: date,
        end_date: date,
        project_id: int,
    ) -> bool:
        """Process a single document in the batch"""

        # Load and store all batch_doc attributes you'll need first
        batch_id = batch_doc.batch_id
        document_id = batch_doc.document_id

        logger.info(f"Starting processing for document ID: {document_id}")
        temp_pdf_path = None

        try:
            # Get document details
            document_query = await db.execute(
                select(DocumentModel).where(DocumentModel.document_id == document_id)
            )
            document = document_query.scalar_one_or_none()
            document_query.close()  # Explicitly close the result

            if not document:
                logger.error(f"Document not found: {document_id}")
                return False

            # Skip processing for placeholder documents
            if document.file_path_name == "error_placeholder":
                return False

            # Extract container/blob from stored path
            blob_name = document.file_path_name

            # Download and validate content
            try:
                content = await self.fetch_blob(
                    blob_name=blob_name,
                    container_name=self.blob_default_container_name,
                    connection_string=self.blob_connection_string,
                )
            except ValueError as e:
                error_message = f"File validation failed: {str(e)}"
                logger.error(error_message)
                
                # Update batch document with failure status
                update_result = await db.execute(
                    update(TimesheetBatchDocument)
                    .where(TimesheetBatchDocument.document_id == document.document_id)
                    .values(
                        status_id=TimesheetBatchDocumentStatus.FAILED[0],
                        reason_notes=error_message,
                        completed_on=datetime.utcnow(),
                    )
                )
                update_result.close()  # Explicitly close the result
                await db.commit()
                return False

            logger.debug(
                f"Content downloaded: {content[:100]}..."
            )  # Log first 100 bytes for debugging

            # Determine file type
            file_type = BatchService.get_file_type(content, blob_name)
            
            if file_type == 'pdf':
                # Save to temporary file for PDF processing
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_pdf:
                    tmp_pdf.write(content)
                    temp_pdf_path = tmp_pdf.name

                logger.debug(f"Saved PDF to: {temp_pdf_path}")

                # Convert PDF to images
                images = BatchService.convert_pdf_to_images(temp_pdf_path)
                logger.info(f"PDF contains {len(images)} page(s)")
                vision_results = []

                # Process each page
                for i, image in enumerate(images):
                    with tempfile.NamedTemporaryFile(
                        delete=False, suffix=".png"
                    ) as tmp_img:
                        image.save(tmp_img.name, "PNG")

                        # Read image bytes for direct Vision API analysis
                        with open(tmp_img.name, "rb") as f:
                            image_bytes = f.read()

                        os.unlink(tmp_img.name)

                    # Analyze image directly with Vision API (no Azure upload needed)
                    analysis = BatchService.analyze_image_direct(image_bytes)
                    vision_results.append({"page": i + 1, "analysis": analysis})

            elif file_type in ['jpeg', 'png','jpg']:
                # Process image directly without conversion
                logger.info(f"Processing {file_type.upper()} image directly")
                
                # Analyze image directly with Vision API
                analysis = BatchService.analyze_image_direct(content)
                vision_results = [{"page": 1, "analysis": analysis}]
                
            else:
                error_message = f"Unsupported file type: {file_type}"
                logger.error(error_message)
                
                # Update batch document with failure status
                update_result = await db.execute(
                    update(TimesheetBatchDocument)
                    .where(TimesheetBatchDocument.document_id == document.document_id)
                    .values(
                        status_id=TimesheetBatchDocumentStatus.FAILED[0],
                        reason_notes=error_message,
                        completed_on=datetime.utcnow(),
                    )
                )
                update_result.close()  # Explicitly close the result
                await db.commit()
                return False

            logger.info(
                f"Processed {len(vision_results)} pages from document {document.document_id}"
            )

            # Build full result and extract timesheet data
            full_result = {"results": vision_results}

            # Extract full text from all pages for timesheet extraction
            full_text = ""
            for page in vision_results:
                analysis = page.get("analysis", {})
                read_result = analysis.get("readResult", {})
                blocks = read_result.get("blocks", [])
                for block in blocks:
                    for line in block.get("lines", []):
                        text = line.get("text", "")
                        if text:
                            full_text += text.strip() + "\n"

            # Extract timesheet data using enhanced parser
            worker_name, client_name, ts_start_date, ts_end_date, entries = (
                BatchService.parse_timesheet_text(full_text)
            )
            logger.info(f"Extracted timesheet data: {entries}")

            # If project_id is not provided, find a matching project
            if project_id is None or project_id == 0:
                project_id = await BatchService.find_matching_project(
                    worker_name=worker_name,
                    db=db,
                    min_vms_match=0.95,
                    min_name_match=0.95,
                )
                if not project_id or project_id <= 0:
                    error_message = f"Invalid project_id {project_id} provided for worker {worker_name}."
                    logger.error(f"Timesheet creation failed: {error_message}")

                    # Update batch document with failure status within a transaction
                    update_result = await db.execute(
                        update(TimesheetBatchDocument)
                        .where(
                            TimesheetBatchDocument.document_id == document.document_id
                        )
                        .values(
                            status_id=TimesheetBatchDocumentStatus.FAILED[0],
                            reason_notes=error_message,
                            completed_on=datetime.utcnow(),
                        )
                    )
                    update_result.close()  # Explicitly close the result
                    await db.commit()
                    # project_id = 1439
                    return False

            project_task_id = await BatchService.get_project_task_id(db, project_id)

            # Build timesheet schema using actual user context
            timesheet_schema = BatchService.build_timesheet_schema(
                worker_name=worker_name,
                start_date=ts_start_date,
                end_date=ts_end_date,
                entries=entries,
                user_id=user_id,
                ip=created_from_ip,
                document_id=document.document_id,
                display_name=document.display_name or "",
                file_path_name=document.file_path_name,
                project_id=project_id,
                project_task_id=project_task_id,
            )
            logger.info(
                f"Parsed timesheet for {worker_name} ({ts_start_date} to {ts_end_date}) with {len(entries)} entries"
            )

            # Update document with extracted text - CONVERT TO JSON STRING
            import json

            extracted_text = json.dumps(timesheet_schema)
            extracted_data = json.loads(extracted_text)
            logger.info(f"Parsed extracted data: {extracted_data}")

            try:
                # Create timesheet using the service with proper exception handling
                service = TimesheetCreateService()

                try:
                    from app.schemas.timesheet import TimesheetCreate

                    timesheet_data = TimesheetCreate.parse_obj(extracted_data)
                except Exception as e:
                    logger.error(f"Validation error in TimesheetCreate: {str(e)}")

                    # Update the batch document with failure status
                    update_result = await db.execute(
                        update(TimesheetBatchDocument)
                        .where(
                            TimesheetBatchDocument.document_id == document.document_id
                        )
                        .values(
                            status_id=TimesheetBatchDocumentStatus.FAILED[0],
                            reason_notes=f"Validation error: {str(e)[:500]}",
                            completed_on=datetime.utcnow(),
                        )
                    )
                    update_result.close()  # Explicitly close the result
                    await db.commit()
                    return False

                # Create the timesheet WITHOUT starting a new transaction
                result = await service._create_timesheet_operations(db, timesheet_data)

                logger.info(f"Result from create_timesheet: {result}")

                if result.success and result.timesheet_no:
                    logger.info(
                        f"Timesheet created successfully: {result.timesheet_no}"
                    )
                    # Update batch document within a transaction
                    update_result = await db.execute(
                        update(TimesheetBatchDocument)
                        .where(
                            TimesheetBatchDocument.document_id == document.document_id
                        )
                        .values(
                            timesheet_no=result.timesheet_no,
                            extracted_text=extracted_text,
                            status_id=TimesheetBatchDocumentStatus.COMPLETED[0],
                            completed_on=datetime.utcnow(),
                        )
                    )
                    update_result.close()  # Explicitly close the result
                    await db.commit()
                    return True
                else:
                    logger.error(f"Timesheet creation failed: {result.message}")
                    # Update batch document with failure status within a transaction
                    update_result = await db.execute(
                        update(TimesheetBatchDocument)
                        .where(
                            TimesheetBatchDocument.document_id == document.document_id
                        )
                        .values(
                            status_id=TimesheetBatchDocumentStatus.FAILED[0],
                            reason_notes=result.message,
                            completed_on=datetime.utcnow(),
                        )
                    )
                    update_result.close()  # Explicitly close the result
                    await db.commit()
                    return False

            except Exception as e:
                logger.error(f"Error creating timesheet: {str(e)}")
                # Update batch document with failure status
                update_result = await db.execute(
                    update(TimesheetBatchDocument)
                    .where(TimesheetBatchDocument.document_id == document.document_id)
                    .values(
                        status_id=TimesheetBatchDocumentStatus.FAILED[0],
                        reason_notes=f"Error: {str(e)[:500]}",
                        completed_on=datetime.utcnow(),
                    )
                )
                update_result.close()  # Explicitly close the result
                await db.commit()
                return False

        except Exception as e:
            logger.error(f"Document processing failed: {str(e)}", exc_info=True)
            # Update batch document with failure status within a transaction
            try:
                update_result = await db.execute(
                    update(TimesheetBatchDocument)
                    .where(TimesheetBatchDocument.document_id == document_id)
                    .values(
                        status_id=TimesheetBatchDocumentStatus.FAILED[0],
                        #reason_notes=f"Processing error: {str(e)[:500]}",
                        reason_notes=f"Processing failed",
                        completed_on=datetime.utcnow(),
                    )
                )
                update_result.close()  # Explicitly close the result
                await db.commit()
            except Exception as ex:
                logger.error(f"Failed to update document status: {str(ex)}")
                return False

        finally:
            # Clean up temporary files
            if temp_pdf_path and os.path.exists(temp_pdf_path):
                try:
                    os.unlink(temp_pdf_path)
                except Exception as e:
                    logger.warning(f"Failed to delete temp file: {str(e)}")

            return True  # If we get here without returning earlier, we succeeded

    def convert_pdf_to_images(file_path):
        """Convert PDF to images using PyMuPDF instead of pdf2image+poppler"""
        pdf = fitz.open(file_path)
        images = []
        for page_num in range(len(pdf)):
            page = pdf.load_page(page_num)
            pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72))
            img_bytes = pix.pil_tobytes(format="png")
            img = Image.open(io.BytesIO(img_bytes))
            images.append(img)
        pdf.close()
        return images

    async def fetch_blob(
        self, blob_name: str, container_name: str = None, connection_string: str = None
    ) -> bytes:
        """
        Fetch a file from Azure Blob Storage with validation.

        Args:
            blob_name: Name of the blob to fetch
            container_name: Name of the container where the blob is stored. If not provided,
                           uses the default container from initialization
            connection_string: Azure Blob Storage connection string. If not provided, uses the one from initialization.

        Returns:
            bytes: The content of the blob

        Raises:
            ValueError: If file is too large, invalid format, or fetch fails.
        """
        conn_str = connection_string or self.blob_connection_string
        if not conn_str:
            self.logger.warning(
                "No Azure Blob connection string provided; cannot fetch blob."
            )
            raise ValueError("No Azure Blob connection string provided")

        # Use default container if not provided
        container = container_name or self.blob_default_container_name
        if not container:
            self.logger.warning(
                "No container name provided and no default container set."
            )
            raise ValueError("No container name provided and no default container set")

        try:
            # Create a blob service client
            async with BlobServiceClient.from_connection_string(
                conn_str
            ) as blob_service_client:
                # Get a container client
                container_client = blob_service_client.get_container_client(container)
                # Get a blob client
                blob_client = container_client.get_blob_client(blob_name)
                
                # Check blob size first
                blob_properties = await blob_client.get_blob_properties()
                file_size = blob_properties.size
                
                # Check if file is over 10MB (10 * 1024 * 1024 bytes)
                max_size = 10 * 1024 * 1024
                if file_size > max_size:
                    error_msg = f"File size ({file_size} bytes) exceeds maximum allowed size ({max_size} bytes)"
                    self.logger.error(error_msg)
                    raise ValueError(error_msg)
                
                # Download the blob
                download_stream = await blob_client.download_blob()
                # Get the blob content
                blob_content = await download_stream.readall()

                # Determine file type
                file_type = BatchService.get_file_type(blob_content, blob_name)
                
                # Validate based on file type
                if file_type == 'pdf':
                    await BatchService.validate_pdf(blob_content)
                elif file_type in ['jpeg', 'png']:
                    await BatchService.validate_image(blob_content)
                else:
                    error_msg = f"Unsupported file type. Only PDF, JPEG, and PNG files are allowed. Detected: {file_type}"
                    self.logger.error(error_msg)
                    raise ValueError(error_msg)

                self.logger.info(
                    "Azure blob fetched and validated: container=%s, blob=%s, size=%d, type=%s",
                    container,
                    blob_name,
                    len(blob_content),
                    file_type,
                )
                return blob_content

        except ValueError:
            # Re-raise validation errors
            raise
        except Exception as e:
            error_msg = f"Azure blob fetch failed: container={container}, blob={blob_name}, error={str(e)}"
            self.logger.error(error_msg, exc_info=True)
            raise ValueError(error_msg)

    # Analyze image using Vision API
    @staticmethod
    def remove_coordinates_from_vision_output(obj):
        if isinstance(obj, dict):
            return {
                key: BatchService.remove_coordinates_from_vision_output(value)
                for key, value in obj.items()
                if key not in {"boundingPolygon", "x", "y"}
            }
        elif isinstance(obj, list):
            return [
                BatchService.remove_coordinates_from_vision_output(item) for item in obj
            ]
        else:
            return obj

    # Call Vision API with image bytes directly
    @staticmethod
    def analyze_image_direct(image_bytes: bytes):
        """Analyze image using Vision API with direct image bytes (no Azure upload needed)"""
        headers = {
            "Ocp-Apim-Subscription-Key": os.getenv("AI_VISION_KEY"),
            "Content-Type": "application/octet-stream",  # Changed from JSON to binary
        }
        params = {
            "features": "read",
            "gender-neutral-caption": "true",
            "model-version": "latest",
            "language": "en",
            "api-version": "2024-02-01",
        }

        # Clean the endpoint URL to remove any extra quotes
        clean_endpoint = os.getenv("AI_VISION_ENDPOINT").strip('"').strip("'")

        # Send image bytes directly instead of URL
        response = requests.post(
            clean_endpoint, headers=headers, params=params, data=image_bytes
        )

        response.raise_for_status()
        response_json = response.json()
        cleaned_json = BatchService.remove_coordinates_from_vision_output(response_json)

        text_content = []

        # Extract text from blocks -> lines
        for block in response_json["readResult"].get("blocks", []):
            for line in block.get("lines", []):
                if "text" in line:
                    text_content.append(line["text"])

        # Join all extracted text with newlines
        joined_text = "\n".join(text_content)
        logger.debug(
            f"Vision API response (direct): {response.status_code} - {joined_text}"
        )
        return cleaned_json

    # Call Vision API
    def analyze_image(blob_url: str):
        headers = {
            "Ocp-Apim-Subscription-Key": os.getenv("AI_VISION_KEY"),
            "Content-Type": "application/json",
        }
        params = {
            "features": "read",
            "gender-neutral-caption": "true",
            "model-version": "latest",
            "language": "en",
            "api-version": "2024-02-01",
        }
        data = {"url": blob_url}
        # Clean the endpoint URL to remove any extra quotes
        clean_endpoint = os.getenv("AI_VISION_ENDPOINT").strip('"').strip("'")
        response = requests.post(
            clean_endpoint, headers=headers, params=params, json=data
        )

        response.raise_for_status()
        response_json = response.json()
        cleaned_json = BatchService.remove_coordinates_from_vision_output(response_json)

        text_content = []

        # Extract text from blocks -> lines
        for block in response_json["readResult"].get("blocks", []):
            for line in block.get("lines", []):
                if "text" in line:
                    text_content.append(line["text"])

        # Join all extracted text with newlines
        joined_text = "\n".join(text_content)
        logger.debug(
            f"Vision API response for {blob_url}: {response.status_code} - {joined_text}"
        )
        return cleaned_json

    def extract_text_from_vision_result(analysis: Dict) -> str:
        """Extract combined text from Vision API analysis result"""
        blocks = analysis.get("readResult", {}).get("blocks", [])
        text_lines = []
        for block in blocks:
            for line in block.get("lines", []):
                text_lines.append(line.get("text", ""))
        return "\n".join(text_lines)

    def parse_date(date_str: str, default_year: str = "2025") -> str:
        """Parse various date formats into YYYY-MM-DD with enhanced MM-DD handling"""
        try:
            # Handle MM-DD Day (e.g., 7-14 Mon) without year
            match = re.match(r"(\d{1,2})-(\d{1,2})(?:\s+\w{3})?$", date_str)
            if match:
                month, day = match.groups()
                return f"{default_year}-{month.zfill(2)}-{day.zfill(2)}"

            # Handle MM/DD/YYYY or MM-DD-YYYY
            match = re.match(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", date_str)
            if match:
                month, day, year = match.groups()
                if len(year) == 2:
                    year = f"20{year}"
                return f"{year}-{month.zfill(2)}-{day.zfill(2)}"

            # Handle YYYY-MM-DD
            if re.match(r"\d{4}-\d{2}-\d{2}", date_str):
                return date_str

            # Handle month name formats (e.g., Jul 14)
            month_match = re.match(r"(\w{3,9})\s+(\d{1,2})", date_str, re.IGNORECASE)
            if month_match:
                month_name = month_match.group(1)
                day = month_match.group(2)
                return f"{default_year}-{BatchService.month_to_num(month_name)}-{day.zfill(2)}"

            logger.warning(f"Invalid date format: {date_str}")
            return ""
        except Exception as e:
            logger.error(f"Error parsing date {date_str}: {e}")
            return ""

    def map_hour_type(type_str: str) -> int:
        """Map hour type text to numeric ID"""
        if not type_str:
            return 1
        clean_str = re.sub(r"[^a-z]", "", type_str.lower())
        for key, value in BatchService.HOUR_TYPE_MAP.items():
            if key in clean_str:
                return value
        logger.warning(f"Unknown hour type: {type_str}, defaulting to Regular")
        return 1

    def month_to_num(month_str: str) -> str:
        """Convert month name or abbreviation to number (01-12)"""
        month_map = {
            "Jan": "01",
            "January": "01",
            "Feb": "02",
            "February": "02",
            "Mar": "03",
            "March": "03",
            "Apr": "04",
            "April": "04",
            "May": "05",
            "Jun": "06",
            "June": "06",
            "Jul": "07",
            "July": "07",
            "Aug": "08",
            "August": "08",
            "Sep": "09",
            "September": "09",
            "Oct": "10",
            "October": "10",
            "Nov": "11",
            "November": "11",
            "Dec": "12",
            "December": "12",
        }
        return month_map.get(month_str.strip(), "01")

    def parse_time(time_str: str) -> str:
        """Parse various time formats into HH:MM:SS (24-hour format)"""
        if not time_str or time_str.lower() in ["n/a", "na"]:
            return ""
        try:
            time_str = re.sub(r"[\s.]", "", time_str).upper()
            match = re.match(r"(\d{1,2}):?(\d{2})?([AP]M)?", time_str, re.IGNORECASE)
            if match:
                hour = int(match.group(1))
                minute = int(match.group(2)) if match.group(2) else 0
                period = match.group(3).upper() if match.group(3) else ""
                if period == "PM" and hour != 12:
                    hour += 12
                elif period == "AM" and hour == 12:
                    hour = 0
                return f"{hour:02d}:{minute:02d}:00"
            logger.warning(f"Invalid time format: {time_str}")
            return ""
        except Exception as e:
            logger.error(f"Error parsing time {time_str}: {e}")
            return ""

    def _clean_text_lines_for_name_extraction(text: str) -> str:
        """
        Remove lines likely to be headers, organizations, or non-person content
        while preserving potential name-containing lines with more flexible rules.
        """
        lines = text.strip().splitlines()
        cleaned_lines = []

        # Common false positive indicators
        org_indicators = r"\b(?:university|center|medical|llc|inc|corp|clinic|wexner|department|group|health|systems|services)\b"
        header_indicators = r"^(?:to|client|facility|hospital|location|address|phone|fax|email|date|id|approv)"

        for line in lines:
            line_clean = line.strip()
            if not line_clean or re.match(r"^[\W_]+$", line_clean):
                continue

            words = line_clean.split()
            word_count = len(words)

            # Skip lines with organization indicators or header-like patterns
            if (
                re.search(org_indicators, line_clean, re.IGNORECASE)
                or re.match(header_indicators, line_clean, re.IGNORECASE)
                or (word_count > 6 and not any(w[0].isupper() for w in words[1:]))
                or (line_clean.isupper() and word_count > 4)
            ):
                continue

            cleaned_lines.append(line_clean)

        return "\n".join(cleaned_lines)

    def normalize_name(name: str) -> str:
        """Handle various name formats and clean special characters"""
        # Remove non-alphabet characters except spaces, hyphens and periods
        cleaned = re.sub(r"[^a-zA-Z\s\-\.]", "", name).strip()

        # Handle "Last, First" format
        if "," in cleaned:
            parts = [p.strip() for p in cleaned.split(",")]
            if len(parts) >= 2:
                return f"{parts[1]} {parts[0]}"
            return " ".join(reversed(parts))

        # Handle "First M. Last" format with extra spaces
        return re.sub(r"\s+", " ", cleaned)

    def extract_worker_name(spacy_doc, text_str: str) -> Optional[str]:
        """Enhanced worker name extraction with multiple strategies - spaCy first, then regex"""
        # Strategy 1: Contextual NER near timesheet keywords using spaCy
        for ent in spacy_doc.ents:
            if ent.label_ == "PERSON":
                context_window = text_str[
                    max(0, ent.start_char - 20) : min(len(text_str), ent.end_char + 30)
                ].lower()
                if any(
                    kw in context_window
                    for kw in ["timesheet", "employee", "worker", "provider", "name"]
                ):
                    return BatchService.normalize_name(ent.text)

        # Strategy 2: Look for PERSON entities near the beginning of the document
        person_entities = [ent for ent in spacy_doc.ents if ent.label_ == "PERSON"]
        if (
            person_entities and person_entities[0].start_char < 300
        ):  # In first 300 chars
            if " " in person_entities[0].text:  # Require at least a first and last name
                return BatchService.normalize_name(person_entities[0].text)

        # Strategy 3: Look for name patterns in document structure with regex
        patterns = [
            r"Worker\s*\n([A-Z][a-z]+,\s*[A-Z][a-z]+)",
            r"Worker\s*\n([A-Z][a-z]+,\s*[A-Z][a-z]+)(?=\()",
            r"(?:worker|employee|provider|name)[\s:\-]*([A-Z][a-zA-Z\.\-]+(?:\s+[A-Z][a-zA-Z\.\-]+){1,3})",
            r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\s+timesheet)",
            r"prepared by:\s*([A-Z][a-zA-Z\-]+\s+[A-Z][a-zA-Z\-]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text_str, re.IGNORECASE | re.MULTILINE)
            if match:
                return BatchService.normalize_name(match.group(1))

        # Strategy 4: Look for capitalized name patterns in cleaned text
        name_candidate = re.search(
            r"^\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\s*$", text_str, re.MULTILINE
        )
        if name_candidate:
            return BatchService.normalize_name(name_candidate.group(1))

        return None

    def extract_client_name_from_doc(spacy_doc, text_str: str) -> Optional[str]:
        """Enhanced client name extraction with multiple strategies - spaCy first, then regex"""
        # Strategy 1: ORG entities near client keywords using spaCy
        for ent in spacy_doc.ents:
            if ent.label_ == "ORG":
                context_window = text_str[
                    max(0, ent.start_char - 30) : min(len(text_str), ent.end_char + 30)
                ].lower()
                if any(
                    kw in context_window
                    for kw in ["client", "buyer", "facility", "vendor", "location"]
                ):
                    # Further validate - eliminate false positives
                    if len(ent.text) > 3 and not re.search(
                        r"\b(?:timesheet|employee|worker|page|\d{4})\b",
                        ent.text.lower(),
                    ):
                        return ent.text.strip()

        # Strategy 2: Pattern matching with client indicators (using regex)
        patterns = [
            r"(?:client|buyer|facility|vendor)[\s:\-]+([A-Z][a-zA-Z& ]{2,40})",
            r"working at\s*(.+)",
            r"client name:\s*([^\n]+)",
            r"location:\s*([^\n]+)",
            r"(?:hospital|facility):\s*([^\n]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text_str, re.IGNORECASE | re.MULTILINE)
            if match:
                candidate = match.group(1).strip()
                if len(candidate) > 3 and not re.search(
                    r"\b(?:timesheet|employee|worker|page|\d{4})\b",
                    candidate,
                    re.IGNORECASE,
                ):
                    return candidate

        # Strategy 3: Look for capitalized organization-like phrases
        org_pattern = r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Group|Solutions|Systems|Services|Inc|LLC|Corp|Hospital|Medical|Center))\b"
        org_match = re.search(org_pattern, text_str)
        if org_match:
            return org_match.group(0)

        return None

    def extract_entities(text: str) -> Dict[str, str]:
        """
        Extract worker name and client name from a timesheet-like document,
        using spaCy for NER when available and falling back to regex.
        Returns dict with worker_name and client_name.
        """
        # Preprocess text while preserving potential name candidates
        cleaned_text = BatchService._clean_text_lines_for_name_extraction(text)
        result = {"worker_name": "Unknown", "client_name": "Unknown"}

        # Try spaCy processing first
        try:
            import spacy

            try:
                if "nlp" not in globals():
                    try:
                        nlp = spacy.load("en_core_web_sm")
                    except OSError:
                        # Download model if not available
                        import subprocess

                        subprocess.run(
                            ["python", "-m", "spacy", "download", "en_core_web_sm"],
                            check=True,
                        )
                        nlp = spacy.load("en_core_web_sm")

                # Process with spaCy
                doc = nlp(cleaned_text)
                logger.debug("Successfully processed text with spaCy")

                # Try spaCy-based name extraction
                worker_name = BatchService.extract_worker_name(doc, cleaned_text)
                if worker_name:
                    result["worker_name"] = worker_name
                    logger.debug(f"Worker name identified via spaCy: {worker_name}")

                client_name = BatchService.extract_client_name_from_doc(
                    doc, cleaned_text
                )
                if client_name:
                    result["client_name"] = client_name
                    logger.debug(f"Client name identified via spaCy: {client_name}")

            except Exception as e:
                logger.warning(f"Error in spaCy processing: {str(e)}")
        except ImportError:
            logger.warning("spaCy not installed, using regex-only parsing")

        # If spaCy failed or didn't find names, fall back to regex approaches
        # (Keep all existing regex code)
        if result["worker_name"] == "Unknown":
            # Improved fallback: look for name patterns near "Worker" keyword
            worker_section = re.search(
                r"Worker\s*[:]?\s*(.*?)(?:\n|$)", cleaned_text, re.IGNORECASE
            )
            if worker_section:
                worker_line = re.sub(
                    r"\s*\([^)]*\)", "", worker_section.group(1).strip()
                )
                # Extract name from the worker line
                name_match = re.search(
                    r"([A-Z][a-z]+(?:,\s*)?[A-Z][a-z]+)", worker_line
                )
                if name_match:
                    result["worker_name"] = BatchService.normalize_name(
                        name_match.group(1)
                    )
                    logger.debug(
                        f"Worker name from worker section: {result['worker_name']}"
                    )

        # Additional regex fallbacks for worker name
        if result["worker_name"] == "Unknown":
            # Look for name-like patterns in first 5 lines
            first_lines = "\n".join(text.splitlines()[:5])
            name_match = re.search(
                r"([A-Z][a-z]+(?:\s+[A-Z][a-zA-Z\.]+)+)", first_lines
            )
            if name_match:
                result["worker_name"] = BatchService.normalize_name(name_match.group(0))
                logger.debug(f"Worker name from first lines: {result['worker_name']}")

        # If client name wasn't found via spaCy, try regex
        if result["client_name"] == "Unknown":
            client_patterns = [
                r"(?:client|buyer|facility|vendor)[:\s]+([A-Z][a-zA-Z0-9\s&.,]+)",
                r"(?:location|site):\s*([A-Z][a-zA-Z0-9\s&.,]+)",
            ]

            for pattern in client_patterns:
                match = re.search(pattern, cleaned_text, re.IGNORECASE)
                if match:
                    client_candidate = match.group(1).strip()
                    if len(client_candidate) > 3 and not re.search(
                        r"\b(?:timesheet|employee|worker|page)\b",
                        client_candidate,
                        re.IGNORECASE,
                    ):
                        result["client_name"] = client_candidate
                        logger.debug(f"Client name from regex: {result['client_name']}")
                        break

        # Final validation to prevent false positives
        if (
            "rate" in result["worker_name"].lower()
            or "category" in result["worker_name"].lower()
        ):
            result["worker_name"] = "Unknown"

        return result

    def extract_person_name(text: str) -> str:
        """
        Extract a human name using spaCy's NER with enhanced contextual rules,
        falling back to regex if needed.
        Returns 'Unknown' if no reasonable name is found.
        """
        cleaned_text = BatchService._clean_text_lines_for_name_extraction(text)

        # Step 1: Enhanced spaCy NER
        try:
            import spacy

            if "nlp" not in globals():
                try:
                    nlp = spacy.load("en_core_web_sm")
                except OSError:
                    import subprocess

                    subprocess.run(
                        ["python", "-m", "spacy", "download", "en_core_web_sm"],
                        check=True,
                    )
                    nlp = spacy.load("en_core_web_sm")

            doc = nlp(cleaned_text)

            # Strategy 1: Contextual ranking of PERSON entities
            person_entities = []
            for ent in doc.ents:
                if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
                    # Score entities based on context
                    score = 1.0
                    context_window = cleaned_text[
                        max(0, ent.start_char - 30) : min(
                            len(cleaned_text), ent.end_char + 30
                        )
                    ].lower()

                    # Boost score for entities near timesheet keywords
                    if any(
                        kw in context_window
                        for kw in [
                            "timesheet",
                            "employee",
                            "worker",
                            "name",
                            "provider",
                        ]
                    ):
                        score += 2.0

                    # Boost for entities near the beginning of text
                    if ent.start_char < 300:
                        score += 1.0

                    # Boost for entities with more than just first+last
                    if len(ent.text.split()) > 2:
                        score += 0.5

                    # Store entity with its score
                    person_entities.append((ent.text, score))

            # Select highest scored entity if available
            if person_entities:
                best_person = max(person_entities, key=lambda x: x[1])
                name = best_person[0].strip()
                logger.debug(f"Found person with NER (score {best_person[1]}): {name}")
                return name

            # Strategy 2: Look for name-like patterns in token sequences
            potential_names = []
            for i, token in enumerate(doc):
                if (
                    token.is_alpha
                    and token.is_title
                    and i < len(doc) - 1
                    and doc[i + 1].is_alpha
                    and doc[i + 1].is_title
                ):
                    name_candidate = token.text + " " + doc[i + 1].text

                    # Check if tokens have PROPN (proper noun) POS tags
                    if token.pos_ == "PROPN" and doc[i + 1].pos_ == "PROPN":
                        potential_names.append((name_candidate, 2.0))
                    else:
                        potential_names.append((name_candidate, 1.0))

            if potential_names:
                best_candidate = max(potential_names, key=lambda x: x[1])
                logger.debug(f"Found name from token patterns: {best_candidate[0]}")
                return best_candidate[0]

            logger.debug("No person found by spaCy strategies")
        except ImportError:
            logger.warning("spaCy not installed, falling back to regex-only parsing")
        except Exception as e:
            logger.error(f"Error in NER processing: {str(e)}")

        # Step 2: Regex fallback (keep your existing patterns)
        name_patterns = [
            r"Worker\s*\n([A-Z][a-z]+,\s*[A-Z][a-z]+)",  # e.g. Worker\nBranch, Jordan
            r"Worker\s*[:]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",  # Worker: First Last
            r"^([A-Z][a-z]+ [A-Z][a-z]+)$",  # Line with full name
            r"^.*\n([A-Z][a-z]+ [A-Z][a-z]+)\n",  # Second line
            r"([A-Z][a-z]+ [A-Z][a-z]+)\s+timesheet",  # Name timesheet
            r"\bName[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b",  # Name: First Last
        ]

        for pattern in name_patterns:
            match = re.search(pattern, cleaned_text, re.MULTILINE)
            if match:
                name = match.group(1).strip()
                logger.debug(f"Extracted fallback name: {name}")
                return name

        logger.warning("No name found; returning 'Unknown'")
        return "Unknown"

    def parse_timesheet_text(text: str) -> Tuple[str, str, str, str, List[Dict]]:
        """Parse timesheet text into structured data with improved pattern matching and spaCy NLP"""
        try:
            name_entities = BatchService.extract_entities(text)
            worker_name = name_entities.get("worker_name", "Unknown")
            client_name = name_entities.get("client_name", "Unknown")
            logger.debug(
                f"Extracted names - Worker: {worker_name}, Client: {client_name}"
            )

            # Initialize spaCy if available for enhanced extraction
            nlp = None
            doc = None
            try:
                import spacy

                if "nlp" not in globals():
                    try:
                        nlp = spacy.load("en_core_web_sm")
                        # Process the text with spaCy
                        doc = nlp(text)
                        logger.debug("Successfully loaded spaCy and processed text")
                    except OSError:
                        import subprocess

                        subprocess.run(
                            ["python", "-m", "spacy", "download", "en_core_web_sm"],
                            check=True,
                        )
                        nlp = spacy.load("en_core_web_sm")
                        doc = nlp(text)
            except Exception as e:
                logger.warning(
                    f"spaCy initialization failed, using regex fallback only: {e}"
                )

            # Extract period
            start_date = end_date = ""
            current_year = datetime.now().year

            # Try spaCy date extraction first if available
            if doc:
                try:
                    dates = []
                    # Extract date entities from spaCy NER
                    for ent in doc.ents:
                        if ent.label_ == "DATE":
                            context = text[
                                max(0, ent.start_char - 30) : min(
                                    len(text), ent.end_char + 30
                                )
                            ]
                            if any(
                                kw in context.lower()
                                for kw in [
                                    "period",
                                    "week",
                                    "from",
                                    "to",
                                    "start",
                                    "end",
                                ]
                            ):
                                dates.append(ent.text)

                    # Try to find date ranges
                    if len(dates) >= 2:
                        try:
                            # Process potential date strings with dateutil parser
                            parsed_dates = []
                            for date_str in dates:
                                try:
                                    parsed = dt_parser.parse(date_str, fuzzy=True)
                                    parsed_dates.append(parsed)
                                except:
                                    pass

                            if len(parsed_dates) >= 2:
                                parsed_dates.sort()
                                start_date = parsed_dates[0].strftime("%Y-%m-%d")
                                end_date = parsed_dates[1].strftime("%Y-%m-%d")
                                logger.debug(
                                    f"Found date range via spaCy: {start_date} to {end_date}"
                                )
                        except Exception as e:
                            logger.debug(f"Error processing spaCy dates: {e}")
                except Exception as e:
                    logger.warning(f"spaCy date extraction failed: {e}")

            # Fall back to regex patterns if spaCy didn't find dates
            if not start_date or not end_date:
                period_patterns = [
                    r"(\w{3,9}\s+\d{1,2})\s*[-–]\s*(\w{3,9}\s+\d{1,2}),?\s*(\d{4})",
                    # Standard date ranges with year
                    r"Period\s*[:]?\s*(\d{4}-\d{2}-\d{2})\s*to\s*(\d{4}-\d{2}-\d{2})",
                    r"Date Range\s*[:]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s*[-–]\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
                    r"(\d{1,2}/\d{1,2}/\d{2,4})\s*[-–to]\s*(\d{1,2}/\d{1,2}/\d{2,4})",
                    r"from\s+(\d{1,2}/\d{1,2}/\d{2,4})\s+to\s+(\d{1,2}/\d{1,2}/\d{2,4})",
                    # Month day patterns with year
                    r"for\s+(\w{3,9}\s+\d{1,2})\s*[-–]\s*(\w{3,9}\s+\d{1,2}),?\s*(\d{4})",
                    # Week ending patterns
                    r"week\s+ending\s+(\d{1,2}/\d{1,2}/\d{2,4})",
                    r"ending\s+(\d{1,2}/\d{1,2}/\d{2,4})",
                    # Payroll period patterns
                    r"pay\s+period\s+(\d{1,2}/\d{1,2}/\d{2,4})\s*[-–]\s*(\d{1,2}/\d{1,2}/\d{2,4})",
                ]

                for pattern in period_patterns:
                    match = re.search(pattern, text, re.IGNORECASE)
                    if match:
                        try:
                            if "week ending" in pattern or "ending" in pattern:
                                # For week ending, calculate start date (assuming 7-day period)
                                end_date = BatchService.parse_date(match.group(1))
                                if end_date:
                                    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
                                    start_dt = end_dt - timedelta(days=6)
                                    start_date = start_dt.strftime("%Y-%m-%d")
                            elif len(match.groups()) == 3:
                                # Month day patterns with year
                                month1_day1 = match.group(1).split()
                                month2_day2 = match.group(2).split()
                                year = match.group(3)
                                start_date = f"{year}-{BatchService.month_to_num(month1_day1[0])}-{month1_day1[1].zfill(2)}"
                                end_date = f"{year}-{BatchService.month_to_num(month2_day2[0])}-{month2_day2[1].zfill(2)}"
                            else:
                                # Standard two-date patterns
                                start_date = BatchService.parse_date(match.group(1))
                                end_date = (
                                    BatchService.parse_date(match.group(2))
                                    if len(match.groups()) > 1
                                    else start_date
                                )

                            if start_date and end_date:
                                logger.debug(
                                    f"Matched period: {start_date} to {end_date}"
                                )
                                break
                        except Exception as e:
                            logger.error(
                                f"Error processing period pattern {pattern}: {e}"
                            )
                            continue

                # Fallback: Look for individual dates in the document
                if not start_date or not end_date:
                    logger.warning(
                        "No period pattern matched, looking for individual dates"
                    )

                    # Look for dates in MM/DD/YYYY or MM-DD-YYYY format
                    date_matches = re.findall(r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text)
                    if len(date_matches) >= 2:
                        # Use first two dates found
                        start_date = BatchService.parse_date(date_matches[0])
                        end_date = BatchService.parse_date(date_matches[1])
                        logger.debug(
                            f"Found dates from text: {start_date} to {end_date}"
                        )
                    elif len(date_matches) == 1:
                        # Single date found, assume it's a week ending
                        end_date = BatchService.parse_date(date_matches[0])
                        if end_date:
                            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
                            start_dt = end_dt - timedelta(days=6)
                            start_date = start_dt.strftime("%Y-%m-%d")

            # Final fallback: Use current week if no dates found
            if not start_date or not end_date:
                logger.warning("No dates found in document, using current week")
                today = datetime.now()
                # Get Monday of current week
                monday = today - timedelta(days=today.weekday())
                friday = monday + timedelta(days=4)
                start_date = monday.strftime("%Y-%m-%d")
                end_date = friday.strftime("%Y-%m-%d")

            # Validate dates are properly formatted
            try:
                start_dt = datetime.strptime(start_date, "%Y-%m-%d")
                end_dt = datetime.strptime(end_date, "%Y-%m-%d")

                # Ensure start_date is before end_date
                if start_dt > end_dt:
                    start_date, end_date = end_date, start_date
                    logger.debug("Swapped start and end dates")

            except ValueError as e:
                logger.error(f"Invalid date format: {e}")
                # Use current week as ultimate fallback
                today = datetime.now()
                monday = today - timedelta(days=today.weekday())
                friday = monday + timedelta(days=4)
                start_date = monday.strftime("%Y-%m-%d")
                end_date = friday.strftime("%Y-%m-%d")

            logger.info(f"Final period: {start_date} to {end_date}")

            # Use year from period for date parsing
            default_year = start_date[:4] if start_date else str(current_year)

            # Enhanced parse_date with year context
            def enhanced_parse_date(date_str: str) -> str:
                return BatchService.parse_date(date_str, default_year=default_year)

            # Generate date range
            date_range = []
            try:
                start = datetime.strptime(start_date, "%Y-%m-%d")
                end = datetime.strptime(end_date, "%Y-%m-%d")
                current = start
                while current <= end:
                    date_range.append(current.strftime("%Y-%m-%d"))
                    current += timedelta(days=1)
                logger.debug(f"Date range: {date_range}")
            except Exception as e:
                logger.error(f"Error generating date range: {e}")

            # Extract entries
            entries = []
            time_ins = {}
            time_outs = {}
            hours_dict = {}
            meal_time_start = {}
            meal_time_end = {}
            shift_types = {}

            # Try spaCy-based time and hour extraction if available
            if doc:
                try:
                    # Extract times using spaCy
                    for sent in doc.sents:
                        sent_text = sent.text.lower()

                        # Find time expressions with context
                        time_matches = []
                        for token in sent:
                            # Look for time patterns in token text
                            if re.search(
                                r"\d{1,2}[:\.]\d{2}\s*[ap]\.?m\.?",
                                token.text,
                                re.IGNORECASE,
                            ):
                                time_matches.append((token.text, token.i))

                        # If we found times, try to determine if they're start/end/meal times
                        if time_matches:
                            # Look for date context
                            date_entity = None
                            for ent in sent.ents:
                                if ent.label_ == "DATE" and re.search(
                                    r"\d{1,2}[/-]\d{1,2}", ent.text
                                ):
                                    date_entity = ent.text
                                    break

                            # If we found a date, try to map times to it
                            if date_entity:
                                date_key = enhanced_parse_date(date_entity)
                                if date_key:
                                    # Find time in/out/meal context
                                    if (
                                        "time in" in sent_text
                                        or "start" in sent_text
                                        or "from" in sent_text
                                    ):
                                        time_ins[date_key] = BatchService.parse_time(
                                            time_matches[0][0]
                                        )
                                    if (
                                        "time out" in sent_text
                                        or "end" in sent_text
                                        or "to" in sent_text
                                    ):
                                        # Use last time if multiple times in sentence
                                        time_outs[date_key] = BatchService.parse_time(
                                            time_matches[-1][0]
                                        )
                                    if (
                                        "meal" in sent_text
                                        or "break" in sent_text
                                        or "lunch" in sent_text
                                    ):
                                        if len(time_matches) >= 2:
                                            meal_time_start[date_key] = (
                                                BatchService.parse_time(
                                                    time_matches[0][0]
                                                )
                                            )
                                            meal_time_end[date_key] = (
                                                BatchService.parse_time(
                                                    time_matches[1][0]
                                                )
                                            )

                    # Try to extract hours with spaCy
                    for sent in doc.sents:
                        sent_text = sent.text.lower()

                        # Look for hour patterns (numbers followed by hr/hour keywords)
                        hour_matches = re.finditer(
                            r"(\d+\.?\d*)\s*(?:hr|hrs|hours?)", sent_text
                        )
                        for match in hour_matches:
                            hours_val = float(match.group(1))

                            # Find date context
                            date_entity = None
                            for ent in sent.ents:
                                if ent.label_ == "DATE" and re.search(
                                    r"\d{1,2}[/-]\d{1,2}", ent.text
                                ):
                                    date_entity = ent.text
                                    break

                            if date_entity:
                                date_key = enhanced_parse_date(date_entity)
                                if date_key and date_key in date_range:
                                    hours_dict[date_key] = hours_val
                except Exception as e:
                    logger.warning(f"spaCy time/hour extraction failed: {e}")

            # Continue with existing methods for extraction
            # Method 1: Extract Time In/Out section
            try:
                time_in_out_section = re.search(
                    r"Time\s*in\s*/\s*time\s*out\s*([\s\S]*?)(?:Time\s*Worked|Total\s*\d+\.\d+)",
                    text,
                    re.IGNORECASE | re.DOTALL,
                )

                if time_in_out_section:
                    section_text = time_in_out_section.group(1)
                    lines = section_text.split("\n")

                    # Find day lines
                    day_lines = []
                    for i, line in enumerate(lines):
                        if re.match(r"\d{1,2}-\d{1,2}\s+\w{3}", line, re.IGNORECASE):
                            day_lines.append(line.strip())

                    # Find time in lines
                    time_in_lines = []
                    for i, line in enumerate(lines):
                        if "Time In" in line:
                            # Collect next 7 lines as potential time in values
                            for j in range(i + 1, i + 8):
                                if j < len(lines) and re.match(
                                    r"\d{1,2}:\d{2}\s*[AP]M", lines[j], re.IGNORECASE
                                ):
                                    time_in_lines.append(lines[j].strip())
                            break

                    # Find time out lines
                    time_out_lines = []
                    for i, line in enumerate(lines):
                        if "Time Out" in line:
                            # Collect next 7 lines as potential time out values
                            for j in range(i + 1, i + 8):
                                if j < len(lines) and re.match(
                                    r"\d{1,2}:\d{2}\s*[AP]M", lines[j], re.IGNORECASE
                                ):
                                    time_out_lines.append(lines[j].strip())
                            break

                    # Map times to dates
                    for idx, day_line in enumerate(day_lines):
                        date_str = day_line.split()[0]
                        formatted_date = enhanced_parse_date(date_str)
                        if formatted_date:
                            if idx < len(time_in_lines):
                                time_ins[formatted_date] = BatchService.parse_time(
                                    time_in_lines[idx]
                                )
                            if idx < len(time_out_lines):
                                time_outs[formatted_date] = BatchService.parse_time(
                                    time_out_lines[idx]
                                )

                meal_section = re.search(
                    r"Meal Break([\s\S]*?)(?:Time Out|Time Worked)", text, re.IGNORECASE
                )
                if meal_section:
                    section_text = meal_section.group(1)

                    # Extract dates from a nearby section for reference
                    date_section = re.search(
                        r"Day([\s\S]*?)(?:Shift|Time in)", text, re.IGNORECASE
                    )
                    dates = []
                    if date_section:
                        date_lines = date_section.group(1).strip().split("\n")
                        for line in date_lines:
                            match = re.search(r"(\d{1,2}-\d{1,2})", line)
                            if match:
                                date_str = match.group(1)
                                date_parts = date_str.split("-")
                                if len(date_parts) == 2:
                                    month, day = date_parts
                                    parsed_date = f"{default_year}-{month.zfill(2)}-{day.zfill(2)}"
                                    dates.append(parsed_date)

                    # Extract meal times
                    meal_times = []
                    lines = section_text.strip().split("\n")
                    for line in lines:
                        start_match = re.search(r"(\d{1,2}:\d{2}\s*[AP]M)", line)
                        if start_match:
                            meal_start = start_match.group(1)
                            end_match = re.search(r"-\s*(\d{1,2}:\d{2}\s*[AP]M)", line)
                            if end_match:
                                meal_end = end_match.group(1)
                                meal_times.append((meal_start, meal_end))

                    # Map meal times to dates
                    for i, date_str in enumerate(dates):
                        if i < len(meal_times):
                            meal_time_start[date_str] = BatchService.parse_time(
                                meal_times[i][0]
                            )
                            meal_time_end[date_str] = BatchService.parse_time(
                                meal_times[i][1]
                            )
                            logger.debug(
                                f"Found meal time: {date_str} = {meal_times[i]}"
                            )
            except Exception as e:
                logger.error(f"Error in meal break extraction: {e}")

            # Method 2: Extract Hours from Time Worked section
            try:
                hours_section = re.search(
                    r"Time\s*Worked\s*([\s\S]*?)(?:Time\s*Sheet|Total\s*[\d.]+)",
                    text,
                    re.IGNORECASE | re.DOTALL,
                )

                if hours_section:
                    section_text = hours_section.group(1)
                    # Extract day-hour pairs
                    matches = re.findall(
                        r"(\d{1,2}-\d{1,2}\s+\w{3})\s+(\d+\.\d{2})", section_text
                    )
                    for date_str, hours in matches:
                        date_key = enhanced_parse_date(date_str.split()[0])
                        if date_key:
                            hours_dict[date_key] = float(hours)

            except Exception as e:
                logger.error(f"Error in hours extraction: {e}")

            # Method 3: Table-based parsing for alternative formats
            if not hours_dict:
                table_pattern = r"(\d{1,2}/\d{1,2}/\d{2,4})\s+(\d+\.\d{2})\s+([\d:]+ [AP]M)?\s*(?:[\d:]+ [AP]M)?\s*.*?(\bRegular\b|\bHoliday\b|\bOrientation\b)?"
                matches = re.findall(table_pattern, text, re.IGNORECASE)
                for date_str, hours, start_time, hour_type in matches:
                    parsed_date = enhanced_parse_date(date_str)
                    if parsed_date and parsed_date not in hours_dict:
                        hours_dict[parsed_date] = float(hours)
                        # Add to time_ins if available
                        if start_time:
                            time_ins[parsed_date] = BatchService.parse_time(start_time)

            # Method 4: Comment-based parsing for regular schedules
            if not hours_dict:
                comment_pattern = r"Comments\s*Monday-Friday,\s*(\d+)\s*hours/day,\s*(\d+)\s*days/week"
                comment_match = re.search(comment_pattern, text, re.IGNORECASE)
                if comment_match:
                    hours_per_day = float(comment_match.group(1))
                    days_per_week = int(comment_match.group(2))
                    for date in date_range[:days_per_week]:
                        if date not in hours_dict:
                            hours_dict[date] = hours_per_day

            # Create entries from extracted data
            for date in date_range:
                hours = hours_dict.get(date, 0.0)
                start_time = time_ins.get(date, "")
                end_time = time_outs.get(date, "")
                hour_type = 1  # Default to regular

                entries.append(
                    {
                        "date": date,
                        "hours": hours,
                        "hour_type": hour_type,
                        "start_time": start_time,
                        "end_time": end_time,
                        "meal_time_start": meal_time_start.get(date, ""),
                        "meal_time_end": meal_time_end.get(date, ""),
                    }
                )

            # Method 5: Enhanced direct hour extraction with date associations
            try:
                # Look for explicitly mentioned hours with dates
                hour_patterns = [
                    r"(?:May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Jan|Feb|Mar|Apr)\s+(\d{1,2})[\s\S]{1,100}?(\d+\.\d+)\s+hrs",
                    r"(\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\s+\d{1,2})\s*[\r\n]+\s*(\d+\.?\d*)\s*(?:hr|hrs|hour|hours)",
                    r"(\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\s+\d{1,2})\s*.*?(\d+\.?\d*)\s*(?:hr|hrs|hour|hours)",
                    # Date followed by hours (common format)
                    r"(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\s+(?:(?:worked|total):?\s*)?(\d+\.?\d*)\s*(?:hr|hrs|hour|hours)",
                    # Date with explicit hour designation
                    r"(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\s+(?:.*?)(\d+\.?\d*)\s*(?:hr|hrs|hour|hours)",
                    # Date + weekday followed by hours
                    r"(\d{1,2}[/-]\d{1,2})(?:\s+\w{3})?\s+(?:.*?)(\d+\.?\d*)\s*(?:hr|hrs|hour|hours)",
                    # Day name + date + hours format
                    r"(?:mon|tue|wed|thu|fri|sat|sun)(?:day)?\s+(\d{1,2}[/-]\d{1,2})\s+(?:.*?)(\d+\.?\d*)\s*(?:hr|hrs|hour|hours)",
                    # Timesheet row pattern: "Tue AM 06/24/2025 1059-2325 11.95"
                    r"(?:mon|tue|wed|thu|fri|sat|sun)(?:day)?\s+(?:am|pm)?\s+\d{1,2}/\d{1,2}/\d{2,4}\s+\d{4}-\d{4}\s+(\d+\.\d+)",
                    # Date in a table row with hours
                    r"(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\s+(?:.*?)\b(\d+\.?\d*)\b(?:(?!date|day).)*$",
                    # Alternative timesheet format: date followed by time range and hours
                    r"\d{1,2}/\d{1,2}/\d{2,4}\s+\d{4}-\d{4}\s+(\d+\.\d+)",
                ]

                for pattern in hour_patterns:
                    hour_matches = re.finditer(
                        pattern, text, re.IGNORECASE | re.MULTILINE
                    )
                    for match in hour_matches:
                        date_str = match.group(1)
                        hours_str = match.group(2)
                        try:
                            parsed_date = enhanced_parse_date(date_str)
                            if parsed_date in date_range:
                                hours_val = float(hours_str)
                                # Only update hours_dict if not already set, or if new value is larger
                                if (
                                    parsed_date not in hours_dict
                                    or hours_dict[parsed_date] < hours_val
                                ):
                                    logger.debug(
                                        f"Found hours directly: {parsed_date} = {hours_val}"
                                    )
                                    hours_dict[parsed_date] = hours_val
                        except (ValueError, TypeError) as e:
                            logger.warning(
                                f"Error parsing date/hours: {date_str}/{hours_str}: {e}"
                            )

                # Look for daily totals section (often at bottom of timesheet)
                daily_totals_match = re.search(
                    r"daily\s+totals?|hours\s+by\s+day|total\s+hours\s+by\s+day",
                    text,
                    re.IGNORECASE,
                )
                if daily_totals_match:
                    totals_section = text[
                        daily_totals_match.start() : min(
                            daily_totals_match.start() + 1000, len(text)
                        )
                    ]

                    # Look for day-specific hours in this section
                    day_hour_matches = re.finditer(
                        r"(mon|tue|wed|thu|fri|sat|sun)(?:day)?[:\s]+(\d+\.?\d*)",
                        totals_section,
                        re.IGNORECASE,
                    )

                    # Map weekdays to dates in our range
                    day_to_date_map = {}
                    if (
                        len(date_range) >= 7
                    ):  # Make sure we have at least a week of dates
                        for date_str in date_range:
                            dt = datetime.strptime(date_str, "%Y-%m-%d")
                            weekday = dt.strftime("%a").lower()  # Mon, Tue, etc.
                            day_to_date_map[weekday] = date_str

                        # Extract hours for each weekday
                        for day_match in day_hour_matches:
                            weekday = day_match.group(1).lower()[
                                :3
                            ]  # Convert to 3-letter abbreviation
                            hours_val = float(day_match.group(2))

                            if weekday in day_to_date_map:
                                date_str = day_to_date_map[weekday]
                                if (
                                    date_str not in hours_dict
                                    or hours_dict[date_str] < hours_val
                                ):
                                    logger.debug(
                                        f"Found weekday hours: {weekday} ({date_str}) = {hours_val}"
                                    )
                                    hours_dict[date_str] = hours_val

                # Extract hours from common timesheet total patterns
                total_hours_section = re.search(
                    r"(?:total|sum|all)\s+hours\s*(?::|=)?\s*(\d+\.?\d*)",
                    text,
                    re.IGNORECASE,
                )
                if total_hours_section:
                    total_hours = float(total_hours_section.group(1))

                    # Check if we have time_ins/time_outs but no hours - distribute the total
                    dates_with_times = [
                        date
                        for date in date_range
                        if date in time_ins or date in time_outs
                    ]
                    if dates_with_times and not any(hours_dict.values()):
                        hours_per_day = total_hours / len(dates_with_times)
                        for date in dates_with_times:
                            hours_dict[date] = hours_per_day
                            logger.debug(
                                f"Distributed from total: {date} = {hours_per_day}"
                            )

            except Exception as e:
                logger.error(f"Error in enhanced hours extraction: {e}", exc_info=True)

            # Method 6: Position-based hour mapping
            try:
                # Find all standalone hour values in the document
                # Look specifically for hours values that appear at the bottom of the sheet
                hours_section_match = re.search(
                    r"(?:Called Off: Forced|Missed Meal).*?(\d+\.\d+)\s+hrs",
                    text,
                    re.IGNORECASE | re.DOTALL,
                )

                if hours_section_match:
                    # Extract the section with daily hours
                    hours_section = text[hours_section_match.start() :]
                    # Get all hour values in this section
                    hour_values = re.findall(
                        r"(\d+\.\d+)\s+hrs", hours_section, re.IGNORECASE
                    )

                    # Filter out 0.00 values as they're likely not daily hours
                    hour_values = [h for h in hour_values if float(h) > 0.0]

                    logger.debug(
                        f"Found {len(hour_values)} non-zero hour values in bottom section: {hour_values}"
                    )

                    # Map to dates - assuming ordered days of the week
                    weekdays = []
                    for date_str in date_range:
                        dt = datetime.strptime(date_str, "%Y-%m-%d")
                        if dt.weekday() < 7:  # All days of the week
                            weekdays.append(date_str)

                    # Map hours to weekdays by position
                    for i, hours_str in enumerate(hour_values):
                        if i < len(weekdays):
                            date_str = weekdays[i]
                            hours_val = float(hours_str)
                            logger.debug(
                                f"Position-mapped hours: {date_str} = {hours_val}"
                            )
                            hours_dict[date_str] = hours_val
            except Exception as e:
                logger.error(
                    f"Error in enhanced position hour mapping: {e}", exc_info=True
                )

            # Calculate hours from times if needed
            for date_str in date_range:
                if (
                    date_str in time_ins
                    and date_str in time_outs
                    and (date_str not in hours_dict or hours_dict[date_str] == 0)
                ):
                    start = time_ins[date_str]
                    end = time_outs[date_str]
                    meal_start_val = meal_time_start.get(date_str, "")
                    meal_end_val = meal_time_end.get(date_str, "")

                    calculated_hours = BatchService.calculate_hours_from_times(
                        start, end, meal_start_val, meal_end_val
                    )

                    if calculated_hours > 0:
                        logger.debug(
                            f"Calculated hours from times: {date_str} = {calculated_hours}"
                        )
                        hours_dict[date_str] = calculated_hours

            # Ensure all dates in period are covered
            full_entries = []
            try:
                start = datetime.strptime(start_date, "%Y-%m-%d")
                end = datetime.strptime(end_date, "%Y-%m-%d")
                current = start
                while current <= end:
                    date_str = current.strftime("%Y-%m-%d")
                    entry = next((e for e in entries if e["date"] == date_str), None)
                    if entry:
                        # If entry exists but has no hours, check hours_dict
                        if date_str in hours_dict:
                            entry["hours"] = hours_dict[date_str]
                        if date_str in time_ins:
                            entry["start_time"] = time_ins[date_str]
                        if date_str in time_outs:
                            entry["end_time"] = time_outs[date_str]
                        if date_str in meal_time_start:
                            entry["meal_time_start"] = meal_time_start[date_str]
                        if date_str in meal_time_end:
                            entry["meal_time_end"] = meal_time_end[date_str]
                        full_entries.append(entry)
                    else:
                        full_entries.append(
                            {
                                "date": date_str,
                                "hours": hours_dict.get(date_str, 0.0),
                                "hour_type": 1,
                                "start_time": time_ins.get(date_str, ""),
                                "end_time": time_outs.get(date_str, ""),
                                "meal_time_start": meal_time_start.get(date_str, ""),
                                "meal_time_end": meal_time_end.get(date_str, ""),
                            }
                        )
                    current += timedelta(days=1)
                entries = full_entries
                logger.debug(f"Full entries: {entries}")
            except Exception as e:
                logger.error(f"Error ensuring full entries: {e}")

            return worker_name, client_name, start_date, end_date, entries
        except Exception as e:
            logger.error(f"Unexpected error in parse_timesheet_text: {e}")
            return "Unknown", "Unknown", "", "", []

    def build_timesheet_schema(
        worker_name: str,
        start_date: str,
        end_date: str,
        entries: List[Dict],
        user_id: int,
        ip: str,
        document_id: int,
        project_id: int,
        project_task_id: int,
        display_name: str,
        file_path_name: str,
    ) -> Dict:

        # Ensure entries is at least an empty list
        entries = entries or []

        # Fix for empty date fields - provide default dates when empty
        today = datetime.now().date()
        default_start_date = today.strftime("%Y-%m-%d")
        default_end_date = (today + timedelta(days=6)).strftime("%Y-%m-%d")

        # Use provided dates if not empty, otherwise use defaults
        final_start_date = (
            start_date if start_date and start_date.strip() else default_start_date
        )
        final_end_date = end_date if end_date and end_date.strip() else default_end_date

        # Process entries only if there are valid ones
        ts_hours = []
        if entries:

            # Ensure entries have valid time formats
            for entry in entries:
                # Default to "00:00:00" for any empty time fields
                entry["start_time"] = entry.get("start_time", "") or "00:00:00"
                entry["end_time"] = entry.get("end_time", "") or "00:00:00"
                entry["meal_time_start"] = (
                    entry.get("meal_time_start", "") or "00:00:00"
                )
                entry["meal_time_end"] = entry.get("meal_time_end", "") or "00:00:00"

                # Calculate hours if times are valid and hours is not already set
                if entry["start_time"] and entry["end_time"] and not entry.get("hours"):
                    entry["hours"] = BatchService.calculate_hours_from_times(
                        entry["start_time"],
                        entry["end_time"],
                        entry["meal_time_start"],
                        entry["meal_time_end"],
                    )

        # Build TSHours array only from valid entries
        ts_hours = [
            {
                "TaskID": project_task_id,
                "TSDate": entry["date"],
                "HourTypeID": entry["hour_type"],
                "Hour": entry["hours"],
                "StartTime": entry["start_time"],
                "MealTimeStart": entry["meal_time_start"],
                "MealTimeEnd": entry["meal_time_end"],
                "EndTime": entry["end_time"],
            }
            for entry in entries
        ]

        return {
            "TimesheetNo": 0,
            "ProjectID": project_id,  # To be filled from vms_red_id table
            "ProjectID": project_id,  # To be filled from vms_red_id table
            "StartDate": final_start_date,
            "EndDate": final_end_date,
            "TimesheetFrequencyID": 1,  # Weekly
            "TimesheetTemplateID": 1,
            "CreatedBy": user_id,
            "CreatedFromIP": ip,
            "TimesheetNote": f"Timesheet for {worker_name}",
            "TimesheetStatusID": 3462,  # Default status ID for pending approval- Under Review
            "TSHours": ts_hours,
            "TSDocument": {
                "FilePathName": file_path_name,
                "DisplayName": display_name,
                "FilePathID": 0,
            },
            "TSDocs": [
                {
                    "FilePathName": file_path_name,
                    "DisplayName": display_name,
                    "FilePathID": 0,
                }
            ],
            "TacitModel": {
                "Document": {
                    "FilePathName": file_path_name,
                    "DisplayName": display_name,
                    "FilePathID": 0,
                },
                "ApproverID": 0,
                "FromIP": ip,
                "TSCreatedOn": datetime.utcnow().isoformat() + "Z",
                "TSCreatedOn": datetime.utcnow().isoformat() + "Z",
            },
            "TSPerdium": [],
            "DocRequestID": 0,
            "IsApproved": 0,
            "ChangeReasonID": 0,
            "RemoveTSAttachement": False,
            "TSDocuments": {
                "FilePathName": str(document_id),
                "DisplayName": display_name,
                "FilePathID": document_id,
            },
        }

    @staticmethod
    def calculate_hours_from_times(
        start_time: str, end_time: str, meal_start: str = "", meal_end: str = ""
    ) -> float:
        """
        Calculate hours worked based on start/end times and meal break times.

        Args:
            start_time: Work start time in "HH:MM:SS" format
            end_time: Work end time in "HH:MM:SS" format
            meal_start: Optional meal break start time in "HH:MM:SS" format
            meal_end: Optional meal break end time in "HH:MM:SS" format

        Returns:
            float: Hours worked (with meal break subtracted if applicable)
        """
        try:
            # Handle empty strings
            if not start_time or not end_time:
                return 0.0

            # Parse times to datetime objects for easier calculation
            # Use a reference date (today) just for the time calculations
            reference_date = datetime.now().date()

            def parse_time_str(time_str):
                if not time_str or time_str == "00:00:00":
                    return None

                # Handle different time formats
                if ":" not in time_str:
                    # Try to convert from other formats
                    if len(time_str) == 6:  # HHMMSS format
                        time_str = f"{time_str[:2]}:{time_str[2:4]}:{time_str[4:]}"
                    elif len(time_str) == 4:  # HHMM format
                        time_str = f"{time_str[:2]}:{time_str[2:]}:00"
                    else:
                        return None

                try:
                    parts = time_str.split(":")
                    if len(parts) == 2:
                        time_str = f"{time_str}:00"  # Add seconds if missing

                    return datetime.combine(
                        reference_date, datetime.strptime(time_str, "%H:%M:%S").time()
                    )
                except ValueError:
                    return None

            # Parse all time strings
            start_dt = parse_time_str(start_time)
            end_dt = parse_time_str(end_time)
            meal_start_dt = parse_time_str(meal_start)
            meal_end_dt = parse_time_str(meal_end)

            if not start_dt or not end_dt:
                return 0.0

            # Handle overnight shifts (end time is less than start time)
            if end_dt < start_dt:
                end_dt += timedelta(days=1)

            # Calculate total work duration in hours
            work_duration = (end_dt - start_dt).total_seconds() / 3600.0

            # Subtract meal break if both meal times are provided
            if meal_start_dt and meal_end_dt:
                # Handle case where meal break crosses midnight
                if meal_end_dt < meal_start_dt:
                    meal_end_dt += timedelta(days=1)

                meal_duration = (meal_end_dt - meal_start_dt).total_seconds() / 3600.0
                work_duration -= meal_duration

            # Round to 2 decimal places and ensure positive value
            return round(max(0, work_duration), 2)

        except Exception as e:
            logger.error(f"Error calculating hours from times: {e}")
            return 0.0

    @staticmethod
    async def get_project_data(db: AsyncSession) -> List[Dict]:
        """
        Fetch project-worker data from the optimized database view vw_Project_Min
        Returns list of dictionaries with:
            ProjectID, VMSRef, ClientName, FirstName, LastName, TerminationDate
        """
        # Select only the required fields to optimize query performance
        result = await db.execute(
            select(
                VwProjectMin.project_id,
                VwProjectMin.vms_ref,
                VwProjectMin.client_name,
                VwProjectMin.first_name,
                VwProjectMin.last_name,
                VwProjectMin.termination_date,
            )
        )
        results = result.all()
        result.close()  # Explicitly close the result
        # Map view columns to expected dictionary keys
        return [
            {
                "ProjectID": row.project_id,
                "VMSRef": row.vms_ref,
                "ClientName": row.client_name,
                "FirstName": row.first_name,
                "LastName": row.last_name,
                "TerminationDate": row.termination_date,
            }
            for row in results
        ]

    async def find_matching_project(
        worker_name: str,
        db: AsyncSession,
        min_vms_match: float = 0.95,
        min_name_match: float = 0.95,
    ) -> Optional[int]:
        """
        Find matching project for worker name with database fallback
        """
        # Fetch project data from database
        project_data = await BatchService.get_project_data(db)

        # Normalize worker name for comparison
        normalized_worker = worker_name.strip().upper()
        # logger.info(f"Finding project for worker: {normalized_worker}")

        name_parts = normalized_worker.split()
        if len(name_parts) >= 2:
            reversed_worker = " ".join([name_parts[-1], name_parts[0]]).upper()
        else:
            reversed_worker = normalized_worker

        logger.info(
            f"Finding project for worker: {normalized_worker} (reversed: {reversed_worker})"
        )

        # 1. Try VMSRef exact match
        exact_vms_matches = [
            p
            for p in project_data
            if p["VMSRef"]
            and (
                p["VMSRef"].strip().upper() == normalized_worker
                or p["VMSRef"].strip().upper() == reversed_worker
            )
        ]
        # Log matches outside the list comprehension
        for p in exact_vms_matches:
            logger.info(
                f"Exact VMSRef match: {p['VMSRef']} for worker: {normalized_worker}"
            )

        if exact_vms_matches:
            logger.info(f"Exact VMSRef match found for worker: {normalized_worker}")
            return BatchService._resolve_multiple_matches(exact_vms_matches)

        # 2. Try fuzzy VMSRef match (85%)
        fuzzy_vms_matches = []
        for proj in project_data:
            if not proj["VMSRef"]:
                continue
            vms_ref = proj["VMSRef"].strip().upper()
            similarity = difflib.SequenceMatcher(
                None, vms_ref, normalized_worker
            ).ratio()
            if similarity >= min_vms_match:
                fuzzy_vms_matches.append((proj, similarity))
                logger.info(
                    f"Fuzzy VMSRef match: {vms_ref} ({similarity:.2f}) for worker: {normalized_worker}"
                )

        if fuzzy_vms_matches:
            best_match = max(fuzzy_vms_matches, key=lambda x: x[1])[0]
            logger.info(
                f"Best fuzzy VMSRef match: {best_match['VMSRef']} for worker: {normalized_worker}"
            )
            return best_match["ProjectID"]

        # 3. Try FirstName+LastName combinations
        first_last = normalized_worker.split()
        if len(first_last) >= 2:
            last_first = f"{first_last[-1]}, {first_last[0]}".upper()
            first_last_str = " ".join(first_last).upper()

            name_matches = []
            for proj in project_data:
                # Check standard name format
                full_name = f"{proj['FirstName']} {proj['LastName']}".upper()
                similarity = difflib.SequenceMatcher(
                    None, full_name, first_last_str
                ).ratio()

                # Check lastname, firstname format
                last_first_db = f"{proj['LastName']}, {proj['FirstName']}".upper()
                similarity2 = difflib.SequenceMatcher(
                    None, last_first_db, last_first
                ).ratio()

                if max(similarity, similarity2) >= min_name_match:
                    name_matches.append((proj, max(similarity, similarity2)))

            if name_matches:
                best_match = max(name_matches, key=lambda x: x[1])[0]
                logger.info(
                    f"Best name match: {best_match['FirstName']} {best_match['LastName']} for worker: {normalized_worker}"
                )
                return best_match["ProjectID"]

        # 4. Fallback to ClientName fuzzy match
        client_matches = []
        for proj in project_data:
            if not proj["ClientName"]:
                continue
            client = proj["ClientName"].strip().upper()
            similarity = difflib.SequenceMatcher(
                None, client, normalized_worker
            ).ratio()
            if similarity >= min_name_match:
                logger.info(
                    f"Fuzzy ClientName match: {client} ({similarity:.2f}) for worker: {normalized_worker}"
                )
                client_matches.append((proj, similarity))

        if client_matches:
            best_match = max(client_matches, key=lambda x: x[1])[0]
            logger.info(
                f"Best ClientName match: {best_match['ClientName']} for worker: {normalized_worker}"
            )
            return best_match["ProjectID"]

        return 0

    @staticmethod
    def _resolve_multiple_matches(matches: List[Dict]) -> Optional[int]:
        """Handle multiple matches by termination date priority"""
        # 1. Prefer active workers (no termination date)
        active_matches = [m for m in matches if not m["TerminationDate"]]
        logger.debug(f"Active matches found: {len(active_matches)}")

        if active_matches:
            return active_matches[0]["ProjectID"]

        # 2. Fallback to most recently terminated
        terminated_matches = [m for m in matches if m["TerminationDate"]]
        if terminated_matches:
            # Sort by most recent termination date
            terminated_matches.sort(key=lambda x: x["TerminationDate"], reverse=True)
            return terminated_matches[0]["ProjectID"]

        # 3. Return first match if no termination dates at all
        return matches[0]["ProjectID"] if matches else None

    @staticmethod
    async def get_project_task_id(db: AsyncSession, project_id: int) -> int:
        """
        Fetch the first project task ID for a specific project ID

        Args:
            db: Database session
            project_id: Project ID to fetch task for

        Returns:
            ProjectTaskID (int) or 0 if none found
        """
        try:
            # Query ProjectTask table for the specific project ID
            result = await db.execute(
                select(ProjectTask.ProjectTaskID)
                .where(ProjectTask.ProjectID == project_id)
                .order_by(ProjectTask.ProjectTaskID)
                .limit(1)
            )

            task_id = result.scalar_one_or_none()
            result.close()  # Explicitly close the result
            return task_id if task_id is not None else 0

        except Exception as e:
            logger.error(
                f"Error fetching project task ID for project ID {project_id}: {str(e)}"
            )
            return 0


class TimesheetCreateResult(BaseModel):
    success: bool = Field(
        default=False, description="Indicates if creation was successful"
    )
    message: str = Field(default="", description="Result message or error details")
    timesheet_no: Optional[int] = Field(None, description="ID of the created timesheet")


class TimesheetCreateService:
    async def create_timesheet(
        self, db: AsyncSession, data: TimesheetCreate
    ) -> TimesheetCreateResult:
        try:
            async with db.begin():
                return await self._create_timesheet_operations(db, data)
        except Exception as e:
            if db.in_transaction():
                await db.rollback()
            return TimesheetCreateResult(success=False, message=str(e))

    async def _create_timesheet_operations(
        self, db: AsyncSession, data: TimesheetCreate
    ) -> TimesheetCreateResult:
        # Check for duplicate
        duplicate = await self._check_duplicate(db, data)
        if duplicate:
            return TimesheetCreateResult(
                success=False, message="Timesheet already exists for this period"
            )

        # Create timesheet instance
        ts = await self._create_timesheet_instance(data)
        db.add(ts)
        await db.flush()

        try:
            await self._process_documents(db, data, ts)
            await self._process_details(db, data, ts)
            await self._process_perdiem(db, data, ts)
            # await self._process_workflow(db, data, ts,token)

            # Add audit trail
            audit = AuditTrail(
                item_id=AuditItemTypeConstants.TIMESHEET_CREATION,
                parameter_id=ts.timesheet_no,
                title="Timesheet Created",
                created_by=data.created_by,
                created_on=datetime.now(),
            )
            db.add(audit)

            return TimesheetCreateResult(
                success=True,
                message="Timesheet created successfully",
                timesheet_no=ts.timesheet_no,
            )
        except Exception as e:
            await db.rollback()
            return TimesheetCreateResult(
                success=False, message=f"Timesheet creation failed: {str(e)}"
            )

    async def _check_duplicate(self, db: AsyncSession, data: TimesheetCreate) -> bool:
        result = await db.execute(
            select(func.count()).where(
                Timesheet.project_id == data.project_id,
                Timesheet.start_date == data.start_date,
                Timesheet.end_date == data.end_date,
            )
        )
        # Properly consume the result to avoid connection busy error
        count = result.scalar()
        result.close()  # Explicitly close the result
        return count > 0

    async def _create_timesheet_instance(self, data: TimesheetCreate) -> Timesheet:
        created_on = datetime.now()
        if data.tacit_model and data.tacit_model.ts_created_on:
            created_on = data.tacit_model.ts_created_on

        is_approved = data.timesheet_status_id == TimesheetStatusConstants.APPROVED

        return Timesheet(
            project_id=data.project_id,
            start_date=data.start_date,
            end_date=data.end_date,
            timesheet_frequency_id=data.timesheet_frequency_id,
            timesheet_template_id=data.timesheet_template_id,
            created_by=data.created_by,
            created_on=created_on,
            created_from_ip=data.created_from_ip,
            timesheet_note=data.timesheet_note,
            timesheet_status_id=data.timesheet_status_id,
            is_approved=is_approved,
        )

    async def _process_documents(
        self, db: AsyncSession, data: TimesheetCreate, ts: Timesheet
    ):
        # Main document
        if data.ts_document:
            doc = DocumentModel()
            doc.file_path_name = data.ts_document.file_path_name
            doc.display_name = data.ts_document.display_name
            # doc.file_path_id = data.ts_document.file_path_id
            db.add(doc)
            await db.flush()
            ts.document_id = doc.document_id

        # Tacit approval document
        if data.tacit_model and data.tacit_model.document:
            tacit_doc = DocumentModel()
            tacit_doc.file_path_name = data.tacit_model.document.file_path_name
            tacit_doc.display_name = data.tacit_model.document.display_name
            tacit_doc.file_path_id = data.tacit_model.document.file_path_id
            db.add(tacit_doc)
            await db.flush()

            ts_doc = TimesheetDocument()
            ts_doc.timesheet_no = ts.timesheet_no
            ts_doc.document_id = tacit_doc.document_id
            ts_doc.position_id = DocumentPositionConstants.TACIT_APPROVAL
            ts_doc.created_by = data.tacit_model.approver_id
            ts_doc.created_on = datetime.now()
            db.add(ts_doc)

        # Additional documents
        for add_doc in data.ts_docs:
            doc = DocumentModel()
            doc.file_path_name = add_doc.file_path_name
            doc.display_name = add_doc.display_name
            # doc.file_path_id = add_doc.file_path_id
            db.add(doc)
            await db.flush()

            ts_doc = TimesheetDocument()
            ts_doc.timesheet_no = ts.timesheet_no
            ts_doc.document_id = doc.document_id
            ts_doc.position_id = DocumentPositionConstants.ADDITIONAL_DOCUMENT
            ts_doc.created_by = data.created_by
            ts_doc.created_on = datetime.now()
            db.add(ts_doc)

    async def _process_details(
        self, db: AsyncSession, data: TimesheetCreate, ts: Timesheet
    ):
        valid_hours = [h for h in data.ts_hours if h.hour > 0] or [data.ts_hours[0]]

        for hour in valid_hours:
            detail = TimesheetDetail()
            detail.timesheet_no = ts.timesheet_no
            detail.project_task_id = hour.task_id
            detail.timesheet_date = hour.ts_date
            detail.hours_type_id = hour.hour_type_id
            detail.hours = hour.hour
            detail.start_time = hour.start_time
            detail.meal_time_start = hour.meal_time_start
            detail.meal_time_end = hour.meal_time_end
            detail.end_time = hour.end_time
            do_not_bill = False  # Explicitly set default value
            db.add(detail)

    async def _process_perdiem(
        self, db: AsyncSession, data: TimesheetCreate, ts: Timesheet
    ):
        for perdiem in data.ts_perdiem:
            if perdiem.perdiem_amount > 0:
                ts_perdiem = TimesheetPerdiem()
                ts_perdiem.timesheet_no = ts.timesheet_no
                ts_perdiem.perdiem_amount = perdiem.perdiem_amount
                ts_perdiem.perdiem_type_id = perdiem.perdiem_type_id
                ts_perdiem.timesheet_date = perdiem.TimesheetDate
                ts_perdiem.created_by = data.created_by
                ts_perdiem.created_on = datetime.now()
                db.add(ts_perdiem)


class DataService:
    """
    Service for handling data processing operations.

    This service contains the business logic for processing different
    types of data and files received through Service Bus messages.
    """


    def __init__(self, azure_blob_container_name: str):# , ai_azure_blob_container_name: str):
        self.blob_connection_string = os.getenv("AzureWebJobsStorage")
        self.blob_container = azure_blob_container_name
        self.timesheet_service = TimesheetDataService()
        self.batch_service = BatchService(azure_blob_container_name=azure_blob_container_name)
                                         # ,ai_azure_blob_container_name=ai_azure_blob_container_name)
        self.timesheet_create_service = TimesheetCreateService()


    async def process_batch_documents(
        self,
        customer_id: str,
        data: Dict[str, Any],
        metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Process batch documents for timesheet processing using BatchService.

        Args:
            customer_id: Customer identifier
            data: Data payload containing batch information
            metadata: Additional metadata

        Returns:
            Dict containing processing results
        """
        logger.info(
            "batch_document_processing_started",
            customer_id=customer_id,
            batch_id=data.get("batch_id"),
        )

        try:
            # Extract batch processing parameters
            batch_id = data.get("batch_id")
            user_id = data.get("user_id")
            document_count = data.get("document_count")
            start_date = data.get("start_date")
            end_date = data.get("end_date")
            project_id = data.get("project_id")

            # Validate required parameters
            required_params = [
                "batch_id",
                "user_id",
                "document_count",
                "start_date",
                "end_date",
                "project_id",
            ]
            for param in required_params:
                if param not in data:
                    raise ValueError(f"Missing required parameter: {param}")

            # Create database session for processing
            async with get_db_session(connection_id=customer_id) as db:
                # Call your BatchService to process the batch documents
                result = await self.batch_service.process_batch_documents(
                    db=db,
                    batch_id=batch_id,
                    user_id=user_id,
                    document_count=document_count,
                    start_date=(
                        datetime.fromisoformat(start_date).date()
                        if isinstance(start_date, str)
                        else start_date
                    ),
                    end_date=(
                        datetime.fromisoformat(end_date).date()
                        if isinstance(end_date, str)
                        else end_date
                    ),
                    project_id=project_id,
                    connection_id=customer_id
                )

                logger.info(
                    "batch_document_processing_completed",
                    customer_id=customer_id,
                    batch_id=batch_id,
                    documents_processed=document_count,
                )

                return {
                    "customer_id": customer_id,
                    "batch_id": batch_id,
                    "status": "completed",
                    "documents_processed": document_count,
                    "processing_timestamp": datetime.now(timezone.utc).isoformat(),
                    "metadata": metadata,
                    "result": result,
                }

        except Exception as e:
            logger.error(
                "batch_document_processing_failed",
                customer_id=customer_id,
                batch_id=data.get("batch_id"),
                error=str(e),
            )
            raise


